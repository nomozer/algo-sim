"""Đọc và chọn nội dung bài toán từ PDF / DOCX / văn bản chỉ dẫn — tất định, 0 lượt gọi AI.

Bảo đảm (§4, §10.B–D, §13–§18):
- Xác thực loại tệp bằng magic bytes (PNG/JPEG/WebP, PDF, DOCX), chặn giả đuôi, macro VBA,
  zip-bomb, thực thể XML ngoài (XXE) và liên kết ngoài.
- Đọc DOCX có cấu trúc theo đúng thứ tự đọc: đoạn văn, hộp văn bản nổi (`w:txbxContent`),
  bảng (`w:tbl`), công thức toán OMML (`m:oMath` / `m:oMathPara`), chỉ số trên/dưới (`w:vertAlign`)
  và hình minh họa nhúng (`word/media/*`); báo giới hạn fail-closed khi gặp công thức nhị phân
  OLE cũ không có văn bản thay thế.
- Đọc PDF phân biệt trang có text layer sạch (0 lượt gọi VLM) và trang scan/lỗi font (chỉ
  rasterize đúng trang cần thiết ở độ phân giải đủ đọc).
- Tách nhiều bài toán độc lập (`Bài 1`, `Bài 2`, `Câu 1`...), đối chiếu chỉ dẫn của học sinh
  trong ô nhập đề và hợp nhất dữ kiện bổ sung tường minh mà không suy đoán.
"""

from __future__ import annotations

import base64
import binascii
import contextlib
import ctypes
import io
import itertools
import math
import posixpath
import re
import statistics
import threading
import unicodedata
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
from lxml import etree

from app.ingestion.image import (
    SUPPORTED_IMAGE_MIMES,
    NormalizedImage,
     normalize_image,
    sniff_image_mime,
)
from app.simulation.semantic_program.domain_profile import DOMAIN_HINH_HOC, detect_domain

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 30
MAX_DOCX_ZIP_ENTRIES = 300
MAX_DOCX_UNCOMPRESSED_BYTES = 32 * 1024 * 1024
MAX_DOCX_COMPRESSION_RATIO = 60.0
MAX_DOCX_XML_BYTES = 8 * 1024 * 1024
MAX_DOCX_RELS_BYTES = 512 * 1024
MAX_DOCX_MEDIA_ENTRY_BYTES = 10 * 1024 * 1024
MAX_DOCX_MEDIA_COUNT = 32
MAX_OMML_DEPTH = 64
_ALLOWED_ZIP_COMPRESSION_METHODS = frozenset({zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED})
_ZIP_READ_CHUNK_BYTES = 65_536
# A full page of small print holds under 10,000 characters. A few KB of PDF can unpack to millions of them.
MAX_PDF_PAGE_CHARS = 40_000
MAX_PDF_PAGE_MARKS = 2_000
PDF_SCAN_RENDER_DPI = 200
_PDFIUM_LOCK = threading.Lock()  # PDFium is not thread-safe: every call into it, closing included, holds this lock

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MIME = "application/pdf"

_NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_NS_M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS_V = "urn:schemas-microsoft-com:vml"
_NS_O = "urn:schemas-microsoft-com:office:office"
_NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"

_HEIC_BRANDS = frozenset({b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1", b"avif"})


class InputPrepareRejected(ValueError):
    """Tệp đính kèm hoặc yêu cầu chuẩn bị đầu vào bị từ chối fail-closed."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class EmbeddedFigure:
    figure_id: str
    media_path: str
    raw_bytes: bytes
    anchor_block_index: int


@dataclass(frozen=True)
class DocxExtractionResult:
    full_text: str
    paragraphs: tuple[str, ...]
    table_Texts: tuple[str, ...]
    formula_count: int
    embedded_figures: tuple[EmbeddedFigure, ...]
    has_unreadable_ole_equation: bool


@dataclass(frozen=True)
class PdfPageContent:
    page_number: int
    kind: Literal["text", "scanned", "blank"]
    text: str
    has_figure: bool
    image_count: int
    drawing_count: int
    garbled_text_layer: bool


@dataclass(frozen=True)
class PdfExtractionResult:
    page_count: int
    pages: tuple[PdfPageContent, ...]
    inspected_pages: tuple[int, ...]


@dataclass(frozen=True)
class UserComposerDirective:
    raw_text: str
    target_page: int | None
    target_problem_number: int | None
    target_problem_index: int | None
    topic_keywords: tuple[str, ...]
    supplemental_text: str
    is_standalone_problem: bool


@dataclass(frozen=True)
class TextProblemCandidate:
    candidate_id: str
    index: int
    problem_number: int | None
    label: str
    problem_text: str
    preview_snippet: str
    page_number: int | None
    has_figure: bool
    is_geometry: bool


def _clean_text(s: str) -> str:
    norm = unicodedata.normalize("NFC", s)
    cleaned = "".join(
        ch for ch in norm if ch in "\n\t" or unicodedata.category(ch)[0] != "C"
    )
    return cleaned.replace("\u2212", "-")


def _ext_of(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ""
    return filename[filename.rfind(".") :].lower().strip()


def decode_attachment_base64(content: str) -> bytes:
    """Giải mã base64 có kiểm trần dung lượng trước và sau khi giải mã."""
    if not isinstance(content, str) or not content.strip():
        raise InputPrepareRejected("ATTACHMENT_EMPTY", "Tệp đính kèm rỗng.")
    if len(content) > (MAX_ATTACHMENT_BYTES * 4) // 3 + 16:
        raise InputPrepareRejected(
            "ATTACHMENT_TOO_LARGE",
            f"Tệp đính kèm quá lớn (tối đa {MAX_ATTACHMENT_BYTES // (1024 * 1024)}MB).",
        )
    try:
        raw = base64.b64decode(content, validate=True)
    except (binascii.Error, ValueError) as err:
        raise InputPrepareRejected(
            "ATTACHMENT_INVALID_ENCODING", "Dữ liệu tệp đính kèm không phải base64 hợp lệ."
        ) from err
    if not raw:
        raise InputPrepareRejected("ATTACHMENT_EMPTY", "Tệp đính kèm rỗng.")
    if len(raw) > MAX_ATTACHMENT_BYTES:
        raise InputPrepareRejected(
            "ATTACHMENT_TOO_LARGE",
            f"Tệp đính kèm quá lớn (tối đa {MAX_ATTACHMENT_BYTES // (1024 * 1024)}MB).",
        )
    return raw


def sniff_input_file_kind(
    raw: bytes,
    declared_mime: str | None = None,
    filename: str | None = None,
) -> tuple[Literal["image", "pdf", "docx"], str]:
    """Nhận diện loại tệp thực tế bằng magic bytes và cấu trúc nội bộ (§18)."""
    if not raw:
        raise InputPrepareRejected("ATTACHMENT_EMPTY", "Tệp đính kèm rỗng.")
    if len(raw) > MAX_ATTACHMENT_BYTES:
        raise InputPrepareRejected(
            "ATTACHMENT_TOO_LARGE",
            f"Tệp đính kèm quá lớn (tối đa {MAX_ATTACHMENT_BYTES // (1024 * 1024)}MB).",
        )

    ext = _ext_of(filename)
    mime = (declared_mime or "").strip().lower()

    # 1. HEIC/HEIF/AVIF: báo rõ chưa hỗ trợ trực tiếp thay vì tuyên bố giả hoặc báo lỗi mơ hồ.
    is_heic_magic = len(raw) >= 12 and raw[4:8] == b"ftyp" and raw[8:12] in _HEIC_BRANDS
    if is_heic_magic or ext in (".heic", ".heif") or mime in ("image/heic", "image/heif"):
        raise InputPrepareRejected(
            "UNSUPPORTED_HEIC_FORMAT",
            "Định dạng HEIC/HEIF chưa được hỗ trợ trực tiếp. Em hãy chuyển hoặc chụp lại dưới dạng JPG/PNG.",
        )

    # 2. Ảnh PNG / JPEG / WebP.
    img_mime = sniff_image_mime(raw)
    if img_mime is not None:
        if ext in (".pdf", ".docx", ".doc") or mime in (PDF_MIME, DOCX_MIME):
            raise InputPrepareRejected(
                "FILE_TYPE_MISMATCH",
                "Nội dung tệp là ảnh nhưng phần mở rộng hoặc định dạng khai báo không khớp.",
            )
        if mime and mime != "application/octet-stream" and mime in SUPPORTED_IMAGE_MIMES and mime != img_mime:
            raise InputPrepareRejected(
                "FILE_TYPE_MISMATCH",
                "Nội dung ảnh không khớp định dạng khai báo (tệp có thể bị đổi đuôi).",
            )
        if mime and mime not in SUPPORTED_IMAGE_MIMES and mime != "application/octet-stream":
            raise InputPrepareRejected(
                "UNSUPPORTED_FILE_TYPE",
                f'Định dạng khai báo "{mime}" không khớp với ảnh PNG/JPEG/WEBP.',
            )
        return "image", img_mime

    # 3. PDF (%PDF-).
    if raw.startswith(b"%PDF-"):
        if ext in (".png", ".jpg", ".jpeg", ".webp", ".docx", ".doc") or (
            mime and mime not in (PDF_MIME, "application/octet-stream")
        ):
            raise InputPrepareRejected(
                "FILE_TYPE_MISMATCH",
                "Nội dung tệp là PDF nhưng định dạng khai báo không khớp.",
            )
        return "pdf", PDF_MIME

    # 4. DOCX (gói ZIP OpenXML hợp lệ, không macro, không zip-bomb, streaming byte cap).
    if raw.startswith(b"PK\x03\x04"):
        if ext in (".png", ".jpg", ".jpeg", ".webp", ".pdf") or (
            mime and mime not in (DOCX_MIME, "application/octet-stream", "application/zip")
        ):
            raise InputPrepareRejected(
                "FILE_TYPE_MISMATCH",
                "Nội dung tệp nén không khớp với định dạng ảnh/PDF khai báo.",
            )
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                infos = _validate_docx_archive_metadata(zf, len(raw))
                # Kiểm tra giải nén thực tế (streaming không giữ RAM) để chặn zip-bomb giả header `file_size=0`.
                archive_total = [0]
                raw_len = len(raw)
                for info in infos:
                    if info.is_dir():
                        continue
                    norm_lower = posixpath.normpath(info.filename).lower()
                    if norm_lower.endswith(".rels"):
                        entry_cap = MAX_DOCX_RELS_BYTES
                    elif norm_lower.startswith("word/media/"):
                        entry_cap = MAX_DOCX_MEDIA_ENTRY_BYTES
                    elif norm_lower.endswith(".xml"):
                        entry_cap = MAX_DOCX_XML_BYTES
                    else:
                        entry_cap = MAX_DOCX_MEDIA_ENTRY_BYTES
                    _read_zip_member_bounded(
                        zf,
                        info,
                        max_entry_bytes=entry_cap,
                        raw_size=raw_len,
                        archive_total=archive_total,
                        collect_bytes=False,
                    )
        except InputPrepareRejected:
            raise
        except (zipfile.BadZipFile, OSError, ValueError) as err:
            raise InputPrepareRejected(
                "FILE_CORRUPT", "Không đọc được tệp .docx (tệp bị hỏng hoặc lỗi cấu trúc nén)."
            ) from err
        return "docx", DOCX_MIME

    # 5. Word .doc nhị phân cũ (OLE2).
    if raw.startswith(b"\xd0\xcf\x11\xe0"):
        raise InputPrepareRejected(
            "LEGACY_DOC_UNSUPPORTED",
            "Định dạng Word cũ (.doc) chưa được hỗ trợ. Em hãy lưu tệp dưới dạng .docx hoặc PDF.",
        )

    raise InputPrepareRejected(
        "UNSUPPORTED_FILE_TYPE",
        "Tệp không hợp lệ hoặc định dạng không được hỗ trợ. Chỉ nhận JPG, PNG, WebP, PDF hoặc DOCX.",
    )


def _validate_docx_archive_metadata(zf: zipfile.ZipFile, raw_size: int) -> list[zipfile.ZipInfo]:
    """Kiểm tra chặt metadata archive DOCX: số entry, phương thức nén, mã hóa, trùng tên, ZipSlip & macro (F-06)."""
    infos = zf.infolist()
    if len(infos) > MAX_DOCX_ZIP_ENTRIES:
        raise InputPrepareRejected(
            "ATTACHMENT_ZIP_BOMB",
            "Tệp .docx chứa quá nhiều mục nén bất thường.",
        )
    seen_names: set[str] = set()
    raw_names: set[str] = set()
    lower_names: set[str] = set()
    media_count = 0
    total_declared = 0
    for info in infos:
        fname = info.filename or ""
        if "\\" in fname or fname.startswith("/"):
            raise InputPrepareRejected(
                "FILE_CORRUPT",
                "Đường dẫn mục nén trong tệp .docx không hợp lệ.",
            )
        parts = [p for p in fname.split("/") if p]
        if ".." in parts:
            raise InputPrepareRejected(
                "FILE_CORRUPT",
                "Đường dẫn mục nén trong tệp .docx không hợp lệ.",
            )
        if info.flag_bits & 0x1:
            raise InputPrepareRejected(
                "FILE_CORRUPT",
                "Tệp .docx được mã hóa hoặc đặt mật khẩu nên chưa thể đọc.",
            )
        if not info.is_dir() and info.compress_type not in _ALLOWED_ZIP_COMPRESSION_METHODS:
            raise InputPrepareRejected(
                "ATTACHMENT_ZIP_BOMB",
                "Phương thức nén trong tệp .docx không được hỗ trợ hoặc không an toàn.",
            )
        norm_name = posixpath.normpath(fname)
        norm_lower = norm_name.lower()
        if norm_lower in seen_names:
            raise InputPrepareRejected(
                "FILE_CORRUPT",
                "Tệp .docx chứa mục nén trùng lặp bất thường.",
            )
        seen_names.add(norm_lower)
        raw_names.add(fname)
        lower_names.add(norm_lower)
        if not info.is_dir() and norm_lower.startswith("word/media/"):
            media_count += 1
            if media_count > MAX_DOCX_MEDIA_COUNT:
                raise InputPrepareRejected(
                    "ATTACHMENT_ZIP_BOMB",
                    "Tệp .docx chứa quá nhiều hình ảnh nhúng vượt giới hạn an toàn.",
                )
        total_declared += max(0, int(info.file_size))
    if total_declared > MAX_DOCX_UNCOMPRESSED_BYTES:
        raise InputPrepareRejected(
            "ATTACHMENT_ZIP_BOMB",
            "Dung lượng giải nén của tệp .docx vượt ngưỡng an toàn.",
        )
    if (
        total_declared > 1_048_576
        and (total_declared / float(max(1, raw_size))) > MAX_DOCX_COMPRESSION_RATIO
    ):
        raise InputPrepareRejected(
            "ATTACHMENT_ZIP_BOMB",
            "Tỷ lệ nén của tệp .docx bất thường, từ chối xử lý để bảo vệ tài nguyên.",
        )
    if any(n.endswith("vbaproject.bin") or n.startswith("word/macros/") for n in lower_names):
        raise InputPrepareRejected(
            "DOCX_MACROS_FORBIDDEN",
            "Tệp Word chứa macro (VBA) không được phép chạy. Em hãy lưu sang .docx chuẩn.",
        )
    if "word/document.xml" not in raw_names or "[Content_Types].xml" not in raw_names:
        raise InputPrepareRejected(
            "FILE_TYPE_MISMATCH",
            "Tệp không phải tài liệu Word (.docx) hợp lệ.",
        )
    return infos


def _read_zip_member_bounded(
    zf: zipfile.ZipFile,
    info: zipfile.ZipInfo,
    *,
    max_entry_bytes: int,
    raw_size: int,
    archive_total: list[int],
    collect_bytes: bool = True,
) -> bytes:
    """Giải nén theo từng khối 64 KiB và cưỡng chế kích thước thực tế, chống giả mạo header ZIP."""
    chunks: list[bytes] = []
    entry_read = 0
    declared_size = max(0, int(info.file_size))
    with zf.open(info, "r") as stream:
        while True:
            chunk = stream.read(_ZIP_READ_CHUNK_BYTES)
            if not chunk:
                break
            n = len(chunk)
            entry_read += n
            archive_total[0] += n
            if entry_read > max_entry_bytes:
                raise InputPrepareRejected(
                    "ATTACHMENT_ZIP_BOMB",
                    "Kích thước giải nén thực tế của một mục trong tệp .docx vượt giới hạn an toàn.",
                )
            if archive_total[0] > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise InputPrepareRejected(
                    "ATTACHMENT_ZIP_BOMB",
                    "Dung lượng giải nén thực tế của tệp .docx vượt ngưỡng an toàn.",
                )
            if (
                archive_total[0] > 1_048_576
                and (archive_total[0] / float(max(1, raw_size))) > MAX_DOCX_COMPRESSION_RATIO
            ):
                raise InputPrepareRejected(
                    "ATTACHMENT_ZIP_BOMB",
                    "Tỷ lệ nén thực tế của tệp .docx bất thường, từ chối xử lý để bảo vệ tài nguyên.",
                )
            if entry_read > declared_size:
                raise InputPrepareRejected(
                    "ATTACHMENT_ZIP_BOMB",
                    "Kích thước giải nén thực tế của tệp .docx không khớp với khai báo archive.",
                )
            if collect_bytes:
                chunks.append(chunk)
    return b"".join(chunks) if collect_bytes else b""


def _xml_parser() -> etree.XMLParser:
    return etree.XMLParser(resolve_entities=False, no_network=True, recover=False, huge_tree=False)


def _local_tag(elem: etree._Element) -> str:
    tag = elem.tag
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _is_atomic_math(token: str) -> bool:
    t = token.strip()
    return bool(t) and len(t) <= 6 and bool(re.fullmatch(r"[A-Za-z0-9'′αβγπ°]+", t))


def omml_to_text(elem: etree._Element, _depth: int = 0) -> str:
    """Chuyển cây công thức Word OMML (`m:oMath` / `m:oMathPara`) sang biểu thức toán học rõ ràng."""
    if _depth > MAX_OMML_DEPTH:
        raise InputPrepareRejected(
            "FILE_CORRUPT",
            "Công thức toán học trong tệp .docx có cấu trúc lồng nhau vượt giới hạn an toàn.",
        )
    next_depth = _depth + 1
    name = _local_tag(elem)

    if name == "t":
        return (elem.text or "").strip()

    if name == "f":
        num_el = elem.find(f"{{{_NS_M}}}num")
        den_el = elem.find(f"{{{_NS_M}}}den")
        num = omml_to_text(num_el, next_depth).strip() if num_el is not None else ""
        den = omml_to_text(den_el, next_depth).strip() if den_el is not None else ""
        if not num and not den:
            return ""
        lhs = num if _is_atomic_math(num) else f"({num})"
        rhs = den if _is_atomic_math(den) else f"({den})"
        return f"{lhs}/{rhs}"

    if name == "rad":
        deg_el = elem.find(f"{{{_NS_M}}}deg")
        base_el = elem.find(f"{{{_NS_M}}}e")
        deg = omml_to_text(deg_el, next_depth).strip() if deg_el is not None else ""
        base = omml_to_text(base_el, next_depth).strip() if base_el is not None else ""
        body = base if _is_atomic_math(base) else f"({base})"
        if not deg or deg == "2":
            return f"√{body}"
        if deg == "3":
            return f"∛{body}"
        return f"root({deg}, {base})"

    if name == "sSup":
        base_el = elem.find(f"{{{_NS_M}}}e")
        sup_el = elem.find(f"{{{_NS_M}}}sup")
        base = omml_to_text(base_el, next_depth).strip() if base_el is not None else ""
        sup = omml_to_text(sup_el, next_depth).strip() if sup_el is not None else ""
        if sup in ("'", "′", "\\prime"):
            return f"{base}'"
        if sup in ("''", "″"):
            return f"{base}''"
        if sup in ("°", "o", "0", "\\circ") and re.search(r"\d$", base):
            return f"{base}°" if sup in ("°", "\\circ") else f"{base}^{sup}"
        if sup in ("°", "\\circ"):
            return f"{base}°"
        exp = sup if _is_atomic_math(sup) else f"({sup})"
        return f"{base}^{exp}"

    if name == "sSub":
        base_el = elem.find(f"{{{_NS_M}}}e")
        sub_el = elem.find(f"{{{_NS_M}}}sub")
        base = omml_to_text(base_el, next_depth).strip() if base_el is not None else ""
        sub = omml_to_text(sub_el, next_depth).strip() if sub_el is not None else ""
        return f"{base}_{sub}" if _is_atomic_math(sub) else f"{base}_({sub})"

    if name == "sSubSup":
        base_el = elem.find(f"{{{_NS_M}}}e")
        sub_el = elem.find(f"{{{_NS_M}}}sub")
        sup_el = elem.find(f"{{{_NS_M}}}sup")
        base = omml_to_text(base_el, next_depth).strip() if base_el is not None else ""
        sub = omml_to_text(sub_el, next_depth).strip() if sub_el is not None else ""
        sup = omml_to_text(sup_el, next_depth).strip() if sup_el is not None else ""
        if sup in ("'", "′"):
            return f"{base}'_{sub}"
        return f"{base}_{sub}^{sup}"

    if name == "d":
        beg = "("
        end = ")"
        sep = ", "
        dpr = elem.find(f"{{{_NS_M}}}dPr")
        if dpr is not None:
            b_el = dpr.find(f"{{{_NS_M}}}begChr")
            e_el = dpr.find(f"{{{_NS_M}}}endChr")
            s_el = dpr.find(f"{{{_NS_M}}}sepChr")
            if b_el is not None and f"{{{_NS_M}}}val" in b_el.attrib:
                beg = b_el.attrib[f"{{{_NS_M}}}val"]
            if e_el is not None and f"{{{_NS_M}}}val" in e_el.attrib:
                end = e_el.attrib[f"{{{_NS_M}}}val"]
            if s_el is not None and f"{{{_NS_M}}}val" in s_el.attrib:
                sep = s_el.attrib[f"{{{_NS_M}}}val"]
        parts = [omml_to_text(ch, next_depth).strip() for ch in elem.findall(f"{{{_NS_M}}}e")]
        return f"{beg}{sep.join(p for p in parts if p)}{end}"

    if name == "func":
        fn_el = elem.find(f"{{{_NS_M}}}fName")
        arg_el = elem.find(f"{{{_NS_M}}}e")
        fn = omml_to_text(fn_el, next_depth).strip() if fn_el is not None else ""
        arg = omml_to_text(arg_el, next_depth).strip() if arg_el is not None else ""
        return f"{fn}({arg})" if arg and not arg.startswith("(") else f"{fn}{arg}"

    if name == "eqArr":
        rows = [omml_to_text(ch, next_depth).strip() for ch in elem.findall(f"{{{_NS_M}}}e")]
        return "; ".join(r for r in rows if r)

    if name in ("oMathPara", "oMath", "e", "num", "den", "sup", "sub", "deg", "fName", "r", "box", "borderBox", "acc", "bar", "nary"):
        if name.endswith("Pr"):
            return ""
        chunks: list[str] = []
        for ch in elem:
            ch_name = _local_tag(ch)
            if ch_name.endswith("Pr"):
                continue
            piece = omml_to_text(ch, next_depth)
            if piece:
                chunks.append(piece)
        return "".join(chunks)

    if name.endswith("Pr"):
        return ""

    return "".join(omml_to_text(ch, next_depth) for ch in elem if not _local_tag(ch).endswith("Pr"))


def _load_docx_media_rels(
    zf: zipfile.ZipFile,
    info_by_name: dict[str, zipfile.ZipInfo],
    *,
    raw_size: int,
    archive_total: list[int],
) -> dict[str, str]:
    rels_path = "word/_rels/document.xml.rels"
    rels_info = info_by_name.get(rels_path)
    if rels_info is None:
        return {}
    try:
        rels_bytes = _read_zip_member_bounded(
            zf,
            rels_info,
            max_entry_bytes=MAX_DOCX_RELS_BYTES,
            raw_size=raw_size,
            archive_total=archive_total,
        )
        rel_root = etree.fromstring(rels_bytes, parser=_xml_parser())
    except etree.XMLSyntaxError:
        return {}
    mapping: dict[str, str] = {}
    for rel in rel_root.findall(f"{{{_NS_PKG_REL}}}Relationship"):
        # Tuyệt đối bỏ qua liên kết ngoài (External) để tránh rò rỉ mạng / SSRF (§18).
        if rel.attrib.get("TargetMode", "").lower() == "external":
            continue
        rid = rel.attrib.get("Id", "")
        target = rel.attrib.get("Target", "")
        if not rid or not target:
            continue
        norm_target = posixpath.normpath(posixpath.join("word", target.lstrip("/")))
        if norm_target.startswith("word/media/"):
            mapping[rid] = norm_target
    return mapping


def extract_docx_structured(raw: bytes) -> DocxExtractionResult:
    """Trích xuất văn bản, bảng, công thức OMML, hộp nổi và hình nhúng từ `.docx` (§10.D)."""
    sniff_input_file_kind(raw, DOCX_MIME, "input.docx")

    raw_size = len(raw)
    archive_total = [0]
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            infos = _validate_docx_archive_metadata(zf, raw_size)
            info_by_name = {info.filename: info for info in infos}
            media_rels = _load_docx_media_rels(
                zf, info_by_name, raw_size=raw_size, archive_total=archive_total
            )
            doc_info = info_by_name["word/document.xml"]
            xml_bytes = _read_zip_member_bounded(
                zf,
                doc_info,
                max_entry_bytes=MAX_DOCX_XML_BYTES,
                raw_size=raw_size,
                archive_total=archive_total,
            )
            root = etree.fromstring(xml_bytes, parser=_xml_parser())
            media_cache: dict[str, bytes] = {}
            for mpath in sorted(set(media_rels.values()))[:MAX_DOCX_MEDIA_COUNT]:
                minfo = info_by_name.get(mpath)
                if minfo is not None:
                    media_cache[mpath] = _read_zip_member_bounded(
                        zf,
                        minfo,
                        max_entry_bytes=MAX_DOCX_MEDIA_ENTRY_BYTES,
                        raw_size=raw_size,
                        archive_total=archive_total,
                    )
    except InputPrepareRejected:
        raise
    except (KeyError, zipfile.BadZipFile, etree.XMLSyntaxError, OSError, ValueError) as err:
        raise InputPrepareRejected(
            "FILE_CORRUPT",
            "Không đọc được nội dung tệp .docx (cấu trúc XML bị hỏng).",
        ) from err

    body = root.find(f"{{{_NS_W}}}body")
    if body is None:
        raise InputPrepareRejected("FILE_CORRUPT", "Tệp .docx thiếu phần thân văn bản.")

    paragraphs_out: list[str] = []
    tables_out: list[str] = []
    ordered_lines: list[str] = []
    figures: list[EmbeddedFigure] = []
    seen_rids: set[str] = set()
    formula_count = 0
    unreadable_ole = False

    def collect_drawings(node: etree._Element, block_idx: int) -> None:
        nonlocal unreadable_ole
        for blip in node.findall(f".//{{{_NS_A}}}blip"):
            rid = blip.attrib.get(f"{{{_NS_R}}}embed")
            if rid and rid in media_rels and rid not in seen_rids:
                mpath = media_rels[rid]
                if mpath in media_cache:
                    seen_rids.add(rid)
                    figures.append(
                        EmbeddedFigure(
                            figure_id=f"docx-fig-{len(figures) + 1}",
                            media_path=mpath,
                            raw_bytes=media_cache[mpath],
                            anchor_block_index=block_idx,
                        )
                    )
        for imdata in node.findall(f".//{{{_NS_V}}}imagedata"):
            rid = imdata.attrib.get(f"{{{_NS_R}}}id")
            if rid and rid in media_rels and rid not in seen_rids:
                mpath = media_rels[rid]
                if mpath in media_cache:
                    seen_rids.add(rid)
                    figures.append(
                        EmbeddedFigure(
                            figure_id=f"docx-fig-{len(figures) + 1}",
                            media_path=mpath,
                            raw_bytes=media_cache[mpath],
                            anchor_block_index=block_idx,
                        )
                    )
        for ole in node.findall(f".//{{{_NS_O}}}OLEObject"):
            prog = (ole.attrib.get("ProgID") or "").lower()
            if "equation" in prog or "mathtype" in prog:
                unreadable_ole = True

    def read_paragraph(p_el: etree._Element, block_idx: int, *, allow_textbox: bool = True) -> list[str]:
        nonlocal formula_count
        collect_drawings(p_el, block_idx)
        parts: list[str] = []
        textbox_paras: list[str] = []

        for child in p_el:
            cname = _local_tag(child)
            if cname == "r":
                # Kiểm tra chỉ số trên/dưới trong run thường (`SA^2`, `A_1`).
                vert = ""
                rpr = child.find(f"{{{_NS_W}}}rPr")
                if rpr is not None:
                    va = rpr.find(f"{{{_NS_W}}}vertAlign")
                    if va is not None:
                        vert = va.attrib.get(f"{{{_NS_W}}}val", "")
                run_txt = "".join(t.text or "" for t in child.findall(f"{{{_NS_W}}}t"))
                if child.find(f"{{{_NS_W}}}tab") is not None:
                    run_txt += " "
                if run_txt:
                    if vert == "superscript" and run_txt.strip() not in ("'", "′", "°"):
                        parts.append(f"^{run_txt.strip()}")
                    elif vert == "subscript":
                        parts.append(f"_{run_txt.strip()}")
                    else:
                        parts.append(run_txt)
                if allow_textbox:
                    for txbx in child.findall(f".//{{{_NS_W}}}txbxContent"):
                        for sub_p in txbx.findall(f"{{{_NS_W}}}p"):
                            textbox_paras.extend(read_paragraph(sub_p, block_idx, allow_textbox=False))
            elif cname in ("oMath", "oMathPara"):
                m_txt = omml_to_text(child).strip()
                if m_txt:
                    formula_count += 1
                    parts.append(f" {m_txt} ")
            elif cname in ("hyperlink", "smartTag", "sdtContent"):
                for sub_r in child.findall(f".//{{{_NS_W}}}t"):
                    if sub_r.text:
                        parts.append(sub_r.text)
                for sub_m in child.findall(f".//{{{_NS_M}}}oMath"):
                    m_txt = omml_to_text(sub_m).strip()
                    if m_txt:
                        formula_count += 1
                        parts.append(f" {m_txt} ")

        joined = _clean_text(" ".join("".join(parts).split()))
        out = [joined] if joined else []
        out.extend(tp for tp in textbox_paras if tp)
        return out

    block_cursor = 0
    for child in body:
        cname = _local_tag(child)
        if cname == "p":
            p_lines = read_paragraph(child, block_cursor)
            for pl in p_lines:
                paragraphs_out.append(pl)
                ordered_lines.append(pl)
                block_cursor += 1
        elif cname == "tbl":
            for row in child.findall(f".//{{{_NS_W}}}tr"):
                cell_strs: list[str] = []
                for cell in row.findall(f"{{{_NS_W}}}tc"):
                    cell_parts: list[str] = []
                    for cp in cell.findall(f"{{{_NS_W}}}p"):
                        cell_parts.extend(read_paragraph(cp, block_cursor))
                    c_joined = " ".join(cell_parts).strip()
                    if c_joined:
                        cell_strs.append(c_joined)
                if cell_strs:
                    row_str = " | ".join(cell_strs)
                    tables_out.append(row_str)
                    ordered_lines.append(row_str)
                    block_cursor += 1

    full_text = "\n".join(ordered_lines).strip()
    return DocxExtractionResult(
        full_text=full_text,
        paragraphs=tuple(paragraphs_out),
        table_Texts=tuple(tables_out),
        formula_count=formula_count,
        embedded_figures=tuple(figures),
        has_unreadable_ole_equation=unreadable_ole,
    )


def _is_garbled_pdf_text(text: str) -> bool:
    if not text:
        return False
    if "(cid:" in text.lower():
        return True
    bad = 0
    visible = 0
    for ch in text:
        if ch.isspace():
            continue
        visible += 1
        cp = ord(ch)
        if ch == "\ufffd" or (0xE000 <= cp <= 0xF8FF):
            bad += 1
    return visible >= 8 and (bad / float(visible)) > 0.03


def _is_running_page_furniture(line: str, y0: float, y1: float, page_h: float) -> bool:
    if page_h <= 0:
        return False
    near_edge = y1 <= page_h * 0.055 or y0 >= page_h * 0.945
    if not near_edge:
        return False
    s = line.strip()
    if len(s) > 42:
        return False
    return bool(
        re.fullmatch(r"(?:trang|page)?\s*[-–—]?\s*\d{1,4}(?:\s*/\s*\d{1,4})?\s*[-–—]?", s, flags=re.IGNORECASE)
    )


@contextlib.contextmanager
def _pdf_document(raw: bytes) -> Iterator[pdfium.PdfDocument]:
    """Mở PDF, giữ khoá PDFium suốt lúc dùng, và đổi mọi lỗi của PDFium thành lời từ chối có mã."""
    try:
        with _PDFIUM_LOCK, contextlib.closing(pdfium.PdfDocument(raw)) as doc:
            yield doc
    except pdfium.PdfiumError as err:
        if err.err_code == pdfium_c.FPDF_ERR_PASSWORD:
            raise InputPrepareRejected(
                "PDF_ENCRYPTED",
                "Tệp PDF đang đặt mật khẩu bảo vệ. Em hãy mở khoá tệp hoặc chụp ảnh phần đề bài.",
            ) from err
        raise InputPrepareRejected(
            "FILE_CORRUPT", "Không mở được tệp PDF (tệp bị hỏng hoặc sai cấu trúc)."
        ) from err


_PdfTextBox = tuple[float, float, float, float, str]  # x0, y0, x1, y1, chữ; gốc ở góc trên trái theo chiều đọc


def _pdf_page_lines(page: pdfium.PdfPage) -> tuple[list[_PdfTextBox], float]:
    """Các dòng chữ của trang theo thứ tự trong tệp, dựng từ vị trí từng ký tự, và bề cao trang theo chiều đọc.

    Chỗ ngắt dòng do PDFium tự đoán không dùng được: trang có nhãn hình rải rác làm nó xuống dòng giữa hai từ."""
    left, bottom, right, top = page.get_cropbox()
    lines: list[_PdfTextBox] = []
    box = pdfium_c.FS_RECTF()
    spaced = False
    with contextlib.closing(page.get_textpage()) as textpage:
        count = min(textpage.count_chars(), MAX_PDF_PAGE_CHARS)
        angles = [pdfium_c.FPDFText_GetCharAngle(textpage, i) for i in range(0, count, count // 64 + 1)]
        turn = statistics.mode(round(a / (math.pi / 2)) % 4 for a in angles) if angles else 0  # số góc vuông chữ bị xoay
        for i in range(count):
            code = pdfium_c.FPDFText_GetUnicode(textpage, i)
            if pdfium_c.FPDFText_IsHyphen(textpage, i) == 1:
                code = 0x2D
            elif code == 0 or pdfium_c.FPDFText_HasUnicodeMapError(textpage, i) == 1:
                code = 0xFFFD
            if chr(code).isspace():
                spaced = spaced or code not in (10, 13)
                continue
            if not pdfium_c.FPDFText_GetLooseCharBox(textpage, i, box):
                continue
            x0, x1, y0, y1 = (
                (box.left - left, box.right - left, top - box.top, top - box.bottom),
                (top - box.top, top - box.bottom, right - box.right, right - box.left),
                (right - box.right, right - box.left, box.bottom - bottom, box.top - bottom),
                (box.bottom - bottom, box.top - bottom, box.left - left, box.right - left),
            )[turn]
            if lines:
                lx0, ly0, lx1, ly1, text = lines[-1]
                em = min(y1 - y0, ly1 - ly0)
                # Chỉ số trên/dưới vẫn chồng quá nửa lên dòng; dấu thanh rời nằm lùi lại trên chữ trước nó.
                if min(y1, ly1) - max(y0, ly0) > em * 0.5 and -em <= x0 - lx1 <= em * 2:
                    gap = " " if spaced or x0 - lx1 > em * 0.17 else ""
                    lines[-1] = (min(lx0, x0), min(ly0, y0), max(lx1, x1), max(ly1, y1), text + gap + chr(code))
                    spaced = False
                    continue
            lines.append((x0, y0, x1, y1, chr(code)))
            spaced = False
    # PDFium trả ký hiệu ngoài BMP (vd chữ nghiêng toán học) thành hai nửa UTF-16.
    return [
        (*ln[:4], ln[4].encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")) for ln in lines
    ], (right - left if turn % 2 else top - bottom)


def _pdf_text_blocks(page: pdfium.PdfPage) -> tuple[list[_PdfTextBox], float]:
    """Gộp các dòng liền nhau của cùng một đoạn, rồi xếp các đoạn từ trên xuống, từ trái sang; kèm bề cao trang."""
    lines, page_h = _pdf_page_lines(page)
    blocks: list[_PdfTextBox] = []
    prev_y0 = prev_y1 = 0.0
    for x0, y0, x1, y1, text in lines:
        if blocks:
            bx0, by0, bx1, by1, btext = blocks[-1]
            slack = min(y1 - y0, prev_y1 - prev_y0) * 0.5
        # "Bài 2: …" luôn mở một đoạn mới, dù soạn sát ngay dưới bài trước.
        if blocks and abs(y0 - prev_y1) <= slack and x0 <= bx1 and bx0 <= x1 and not _PROB_HEADING_RE.match(text):
            blocks[-1] = (min(bx0, x0), by0, max(bx1, x1), max(by1, y1), f"{btext}\n{text}")
        else:
            blocks.append((x0, y0, x1, y1, text))
        prev_y0, prev_y1 = y0, y1
    return sorted(blocks, key=lambda b: (round(b[1] / 6.0), b[0])), page_h


def _pdf_figure_marks(page: pdfium.PdfPage) -> tuple[int, int]:
    """Đếm ảnh và nét vẽ nhìn thấy được trên trang (một hình chữ nhật hoặc một đường cong tính là một nét)."""
    images = strokes = 0
    fill, stroke, x, y = ctypes.c_int(), ctypes.c_int(), ctypes.c_float(), ctypes.c_float()
    for obj in itertools.islice(page.get_objects(max_depth=8), MAX_PDF_PAGE_CHARS):
        if strokes >= MAX_PDF_PAGE_MARKS:
            break
        if obj.type == pdfium_c.FPDF_PAGEOBJ_IMAGE:
            images += 1
        elif obj.type == pdfium_c.FPDF_PAGEOBJ_PATH:
            if not pdfium_c.FPDFPath_GetDrawMode(obj, fill, stroke) or not (fill.value or stroke.value):
                continue
            count = min(pdfium_c.FPDFPath_CountSegments(obj), MAX_PDF_PAGE_MARKS)
            segments = [pdfium_c.FPDFPath_GetPathSegment(obj, i) for i in range(count)]
            kinds = [pdfium_c.FPDFPathSegment_GetType(s) for s in segments]
            straight = kinds.count(pdfium_c.FPDF_SEGMENT_LINETO)
            curves = kinds.count(pdfium_c.FPDF_SEGMENT_BEZIERTO) // 3
            corners = []
            for segment in segments[:5]:
                pdfium_c.FPDFPathSegment_GetPoint(segment, x, y)
                corners.append((x.value, y.value))
            # Khung và ô bảng: bốn cạnh, cạnh nào cũng song song với mép trang.
            rectangle = straight in (3, 4) and not curves and all(
                min(abs(a[0] - b[0]), abs(a[1] - b[1])) < 1e-3 for a, b in zip(corners, corners[1:])
            )
            strokes += 1 if rectangle else max(1, straight + curves)
    return images, strokes


def extract_pdf_structured(raw: bytes, *, target_page: int | None = None) -> PdfExtractionResult:
    """Đọc cấu trúc PDF theo từng trang, phân biệt text-layer sạch với trang scan (§10.B, §10.C)."""
    sniff_input_file_kind(raw, PDF_MIME, "input.pdf")

    with _pdf_document(raw) as doc:
        page_count = len(doc)
        if page_count <= 0:
            raise InputPrepareRejected("FILE_CORRUPT", "Tệp PDF không có trang nào.")
        if page_count > MAX_PDF_PAGES:
            raise InputPrepareRejected(
                "PDF_TOO_MANY_PAGES",
                f"Tệp PDF quá dài ({page_count} trang; tối đa {MAX_PDF_PAGES} trang). "
                "Em hãy trích trang chứa đề bài hoặc gõ rõ số trang.",
            )
        if target_page is not None and (target_page < 1 or target_page > page_count):
            raise InputPrepareRejected(
                "PDF_PAGE_OUT_OF_RANGE",
                f"Em yêu cầu trang {target_page} nhưng tệp PDF chỉ có {page_count} trang.",
            )

        indices = [target_page - 1] if target_page is not None else list(range(page_count))
        pages_out: list[PdfPageContent] = []

        for idx in indices:
            with contextlib.closing(doc[idx]) as page:
                blocks, page_h = _pdf_text_blocks(page)
                img_count, draw_count = _pdf_figure_marks(page)
            cleaned_lines: list[str] = []
            for _x0, y0, _x1, y1, btxt in blocks:
                line = " ".join(_clean_text(btxt).split())
                if not line:
                    continue
                if _is_running_page_furniture(line, y0, y1, page_h):
                    continue
                cleaned_lines.append(line)

            joined = "\n".join(cleaned_lines).strip()
            garbled = _is_garbled_pdf_text(joined)
            has_fig = img_count > 0 or draw_count >= 4

            if len(joined) >= 20 and not garbled:
                kind: Literal["text", "scanned", "blank"] = "text"
            elif img_count > 0 or draw_count >= 3 or garbled:
                kind = "scanned"
            else:
                kind = "blank"

            pages_out.append(
                PdfPageContent(
                    page_number=idx + 1,
                    kind=kind,
                    text="" if garbled else joined,
                    has_figure=has_fig,
                    image_count=img_count,
                    drawing_count=draw_count,
                    garbled_text_layer=garbled,
                )
            )

        return PdfExtractionResult(
            page_count=page_count,
            pages=tuple(pages_out),
            inspected_pages=tuple(i + 1 for i in indices),
        )


def render_pdf_page_normalized(raw: bytes, page_number: int) -> NormalizedImage:
    """Chỉ rasterize ĐÚNG MỘT trang PDF cần thiết sang `NormalizedImage` (200 DPI, chặn trần cạnh)."""
    with _pdf_document(raw) as doc:
        if page_number < 1 or page_number > len(doc):
            raise InputPrepareRejected(
                "PDF_PAGE_OUT_OF_RANGE",
                f"Trang {page_number} nằm ngoài phạm vi tệp PDF ({len(doc)} trang).",
            )
        png = io.BytesIO()
        with contextlib.closing(doc[page_number - 1]) as page:
            zoom = min(PDF_SCAN_RENDER_DPI / 72.0, 2600.0 / max(*page.get_size(), 1.0))
            with contextlib.closing(page.render(scale=zoom)) as bitmap:
                bitmap.to_pil().save(png, "PNG")

    return normalize_image(png.getvalue(), "image/png")


_PROB_HEADING_RE = re.compile(
    r"^\s*(?:bài(?:\s+tập)?|câu(?:\s+hỏi)?|ví\s+dụ)\s*(?:số\s*)?(\d{1,3})\s*[:.)\-–]\s*(.*)$",
    flags=re.IGNORECASE,
)

_TOPIC_PHRASES: tuple[str, ...] = (
    "hình chóp cụt",
    "hình chóp",
    "khối chóp",
    "tứ diện",
    "lăng trụ",
    "hình lập phương",
    "hình hộp",
)


def parse_user_composer_instruction(user_text: str | None) -> UserComposerDirective:
    """Phân tích văn bản học sinh gõ kèm tệp đính kèm: chỉ dẫn chọn bài/trang + dữ kiện bổ sung (§4)."""
    raw = _clean_text((user_text or "").strip())
    if not raw:
        return UserComposerDirective(
            raw_text="",
            target_page=None,
            target_problem_number=None,
            target_problem_index=None,
            topic_keywords=(),
            supplemental_text="",
            is_standalone_problem=False,
        )

    low = raw.lower()
    page_m = re.search(r"\btrang\s*(?:số\s*)?(\d{1,3})\b", low)
    target_page = int(page_m.group(1)) if page_m else None

    prob_m = re.search(r"\b(?:bài|câu)\s*(?:tập\s*)?(?:số\s*)?(\d{1,2})\b", low)
    target_prob_num = int(prob_m.group(1)) if prob_m else None
    target_prob_idx = target_prob_num
    if target_prob_idx is None:
        if re.search(r"\b(?:bài|câu)\s+đầu(?:\s+tiên)?\b", low):
            target_prob_idx = 1
        elif re.search(r"\b(?:bài|câu)\s+cuối(?:\s+cùng)?\b", low):
            target_prob_idx = -1

    topics = [kw for kw in _TOPIC_PHRASES if kw in low]
    if "hình chóp cụt" in topics and "hình chóp" in topics:
        topics.remove("hình chóp")

    # Trích dữ kiện bổ sung tường minh (vd: "Hình vẽ nằm trong file, dữ kiện bổ sung là SA = 4.").
    supp = ""
    supp_m = re.search(
        r"(?:dữ\s*kiện\s*bổ\s*sung|giả\s*thiết\s*bổ\s*sung|bổ\s*sung(?:\s*thêm)?|biết\s*thêm|cho\s*thêm)"
        r"\s*(?:là|:)?\s*([^\n]+)",
        raw,
        flags=re.IGNORECASE,
    )
    if supp_m:
        supp = supp_m.group(1).strip().rstrip(".")
    else:
        # Nếu không có cụm "dữ kiện bổ sung" nhưng văn bản chứa đẳng thức/quan hệ toán học cụ thể (`=`, `⊥`, `∥`)
        # và KHÔNG phải cả bài độc lập, giữ phần mệnh đề toán học sau khi gỡ mệnh đề điều hướng tệp.
        has_math_relation = bool(
            re.search(r"(?:=|\bvuông\s+góc\b|\bsong\s+song\b|⊥|∥|\bgóc\s+giữa\b)", raw, flags=re.IGNORECASE)
        )
        is_full_problem = detect_domain(raw) == DOMAIN_HINH_HOC and len(raw) >= 45 and "cho " in low
        if has_math_relation and not is_full_problem:
            stripped = re.sub(
                r"^[^,.;:]*\b(?:trong\s+(?:ảnh|file|tệp|tài\s+liệu)|đính\s+kèm|ở\s+trang\s+\d+)\b[^,.;:]*[,.;:]\s*",
                "",
                raw,
                flags=re.IGNORECASE,
            ).strip().rstrip(".")
            if stripped:
                supp = stripped

    is_standalone = detect_domain(raw) == DOMAIN_HINH_HOC and len(raw) >= 35
    return UserComposerDirective(
        raw_text=raw,
        target_page=target_page,
        target_problem_number=target_prob_num,
        target_problem_index=target_prob_idx,
        topic_keywords=tuple(topics),
        supplemental_text=supp,
        is_standalone_problem=is_standalone,
    )


def merge_supplemental_text(base_problem_text: str, directive: UserComposerDirective) -> str:
    """Hợp nhất dữ kiện bổ sung tường minh của học sinh vào văn bản đề bài mà giữ nguyên mệnh đề gốc."""
    base = base_problem_text.strip()
    supp = directive.supplemental_text.strip()
    if not supp:
        raw_edit = directive.raw_text.strip()
        has_explicit_nav = (
            directive.target_page is not None
            or directive.target_problem_number is not None
            or directive.target_problem_index is not None
            or bool(re.match(r'^\s*(?:giải|làm|chọn|xem)\s+(?:bài|câu)\b', raw_edit, flags=re.IGNORECASE))
        )
        if (
            raw_edit
            and directive.is_standalone_problem
            and len(raw_edit) >= 45
            and 'cho ' in raw_edit.lower()
            and not has_explicit_nav
            and raw_edit != base
        ):
            return raw_edit
        return base
    if supp.lower() in base.lower():
        return base
    sep = "" if base.endswith((".", "?", "!")) else "."
    return f"{base}{sep} Biết {supp}."


def split_text_into_problems(
    text: str,
    *,
    page_number: int | None = None,
    has_figure: bool = False,
) -> list[TextProblemCandidate]:
    """Tách văn bản tài liệu thành danh sách các bài toán độc lập (giữ nguyên ý con `a)`, `b)` trong bài)."""
    lines = [ln.strip() for ln in _clean_text(text).splitlines() if ln.strip()]
    if not lines:
        return []

    raw_items: list[tuple[int | None, str, list[str]]] = []
    preamble_geometry: list[str] = []

    for ln in lines:
        m = _PROB_HEADING_RE.match(ln)
        if m:
            pnum = int(m.group(1))
            rest = m.group(2).strip()
            body_start = f"Bài {pnum}: {rest}".strip() if rest else f"Bài {pnum}:"
            raw_items.append((pnum, f"Bài {pnum}", [rest] if rest else [body_start]))
        else:
            if raw_items:
                raw_items[-1][2].append(ln)
            else:
                # Lọc tiêu đề chương/mục không phải đề toán trước `Bài 1:` nhưng giữ nếu không có đánh số `Bài`.
                if detect_domain(ln) == DOMAIN_HINH_HOC or len(ln) >= 35:
                    preamble_geometry.append(ln)

    candidates: list[TextProblemCandidate] = []
    if not raw_items:
        joined = " ".join(lines).strip()
        is_geo = detect_domain(joined) == DOMAIN_HINH_HOC
        page_tag = f" (Trang {page_number})" if page_number is not None else ""
        snippet = joined if len(joined) <= 140 else f"{joined[:137]}..."
        candidates.append(
            TextProblemCandidate(
                candidate_id=f"text-p{page_number or 1}-1",
                index=1,
                problem_number=None,
                label=f"Đề bài{page_tag}",
                problem_text=joined,
                preview_snippet=snippet,
                page_number=page_number,
                has_figure=has_figure,
                is_geometry=is_geo,
            )
        )
        return candidates

    # Nếu có một bài hình học đứng trước `Bài 2:` mà không ghi chữ `Bài 1:`, giữ nó làm ứng viên đầu.
    if preamble_geometry:
        pre_txt = " ".join(preamble_geometry).strip()
        if detect_domain(pre_txt) == DOMAIN_HINH_HOC:
            raw_items.insert(0, (None, "Đoạn mở đầu", [pre_txt]))

    for idx, (pnum, short_label, body_lines) in enumerate(raw_items, start=1):
        body = " ".join(body_lines).strip()
        if not body:
            continue
        is_geo = detect_domain(body) == DOMAIN_HINH_HOC
        page_tag = f" · Trang {page_number}" if page_number is not None else ""
        fig_tag = " · kèm hình" if has_figure else ""
        snippet = body if len(body) <= 140 else f"{body[:137]}..."
        cid = f"text-p{page_number or 1}-{idx}"
        candidates.append(
            TextProblemCandidate(
                candidate_id=cid,
                index=idx,
                problem_number=pnum,
                label=f"{short_label}{page_tag}{fig_tag}",
                problem_text=body,
                preview_snippet=snippet,
                page_number=page_number,
                has_figure=has_figure,
                is_geometry=is_geo,
            )
        )

    return candidates


def select_text_candidate(
    candidates: list[TextProblemCandidate],
    directive: UserComposerDirective,
    selected_candidate_id: str | None = None,
) -> tuple[TextProblemCandidate | None, list[TextProblemCandidate], str | None]:
    """Chọn bài toán từ danh sách ứng viên văn bản theo chỉ dẫn người dùng (§4, §14).

    Trả `(chosen, matching_pool, error_or_ambiguity_message)`.
    - Không bao giờ tự đoán bài đầu tiên khi có >= 2 bài hình học phù hợp.
    - Nếu người dùng chỉ định rõ `Bài k` hoặc chủ đề mà không khớp bài nào, trả danh sách để chọn.
    """
    if not candidates:
        return None, [], "Tài liệu không có nội dung bài toán nào đọc được."

    # 1. Người dùng vừa chạm chọn trực tiếp một ứng viên từ danh sách gợi ý.
    if selected_candidate_id:
        for c in candidates:
            if c.candidate_id == selected_candidate_id:
                return c, candidates, None

    geo_candidates = [c for c in candidates if c.is_geometry]
    pool = geo_candidates if geo_candidates else candidates

    # 2. Lọc theo trang nếu người dùng ghi rõ `trang X`.
    if directive.target_page is not None:
        page_pool = [c for c in pool if c.page_number == directive.target_page]
        if not page_pool:
            all_on_page = [c for c in candidates if c.page_number == directive.target_page]
            if not all_on_page:
                return (
                    None,
                    pool,
                    f"Không tìm thấy bài toán hình học ở trang {directive.target_page}. Em hãy chọn bài bên dưới.",
                )
            pool = all_on_page
        else:
            pool = page_pool

    # 3. Lọc theo số bài (`Bài 2`, `Câu 3`, `bài đầu`, `bài cuối`).
    if directive.target_problem_number is not None:
        exact_num = [c for c in pool if c.problem_number == directive.target_problem_number]
        if len(exact_num) == 1:
            return exact_num[0], pool, None
        if len(exact_num) > 1:
            pool = exact_num
        elif 1 <= directive.target_problem_number <= len(pool) and all(c.problem_number is None for c in pool):
            return pool[directive.target_problem_number - 1], pool, None
        else:
            return (
                None,
                pool,
                f"Không tìm thấy Bài {directive.target_problem_number} trong tài liệu. Em hãy chọn bài cần dựng.",
            )
    elif directive.target_problem_index == 1 and pool:
        return pool[0], pool, None
    elif directive.target_problem_index == -1 and pool:
        return pool[-1], pool, None

    # 4. Lọc theo từ khoá khối hình người dùng chỉ định (vd: "Chỉ lấy đề hình chóp ở trang 3").
    if directive.topic_keywords:
        kw_matches = [
            c
            for c in pool
            if all(kw in c.problem_text.lower() for kw in directive.topic_keywords)
        ]
        if len(kw_matches) == 1:
            return kw_matches[0], pool, None
        if len(kw_matches) > 1:
            pool = kw_matches
        else:
            return (
                None,
                pool,
                "Không xác định được duy nhất bài khớp mô tả của em. Em chạm chọn bài muốn dựng nhé.",
            )

    # 5. Nếu chỉ có đúng 1 bài hình học trong tài liệu (các mục khác là tiêu đề/mục lục), chọn tự động!
    if len(pool) == 1:
        return pool[0], pool, None

    return (
        None,
        pool,
        f"Tài liệu có {len(pool)} bài toán độc lập. Em chạm chọn bài muốn dựng hình nhé.",
    )
