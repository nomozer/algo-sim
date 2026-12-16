# -*- coding: utf-8 -*-
"""Cycle 0 Phase I: Primary-Source Open-Access Literature Retriever & Audit.

Fetches public arXiv metadata/abstracts (`export.arxiv.org/api/query`), public HTML full text
(`arxiv.org/html/<id>` or `ar5iv.labs.arxiv.org/html/<id>` when available), and public DOI/IJCAI/JMLR
abstracts/HTML where reachable via stdlib `urllib.request`. Records exact HTTP URLs, retrieval status,
text length, section headings, and verbatim key excerpts into `raw/primary_literature_audit.json`.
"""
from __future__ import annotations

from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import cpseq_common as CP  # noqa: E402

HEADERS = {"User-Agent": "AxoResearchAudit/1.0 (academic literature verification; stdlib urllib)"}


def _http_get(url: str, timeout: int = 18) -> tuple[int, str, str]:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final_url = resp.geturl()
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, final_url, raw
    except urllib.error.HTTPError as exc:
        return int(exc.code), url, ""
    except Exception as exc:
        return -1, f"{type(exc).__name__}: {exc}", ""


def _strip_html(raw: str) -> str:
    txt = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _extract_headings(raw: str) -> list[str]:
    out = []
    for m in re.finditer(r"<h[1-4][^>]*>(.*?)</h[1-4]>", raw, flags=re.S | re.I):
        h = _strip_html(m.group(1))
        if h and len(h) < 160 and h not in out:
            out.append(h)
        if len(out) >= 35:
            break
    return out


def _extract_snippets(clean_text: str, keywords: tuple[str, ...], max_snips: int = 6) -> list[str]:
    snips = []
    low = clean_text.lower()
    seen_pos = []
    for kw in keywords:
        idx = low.find(kw.lower())
        if idx == -1:
            continue
        if any(abs(idx - p) < 350 for p in seen_pos):
            continue
        seen_pos.append(idx)
        start = max(0, idx - 180)
        end = min(len(clean_text), idx + 420)
        snips.append(clean_text[start:end].strip())
        if len(snips) >= max_snips:
            break
    return snips


def fetch_arxiv_record(short_name: str, arxiv_id: str, keywords: tuple[str, ...]) -> dict:
    # 1. Atom API metadata
    api_url = f"https://export.arxiv.org/api/query?id_list={arxiv_id}"
    st_api, _, xml_raw = _http_get(api_url)
    title = ""
    authors = []
    summary = ""
    published = ""
    if st_api == 200 and xml_raw:
        try:
            root = ET.fromstring(xml_raw)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            entry = root.find("a:entry", ns)
            if entry is not None:
                title = " ".join((entry.findtext("a:title", "", ns) or "").split())
                summary = " ".join((entry.findtext("a:summary", "", ns) or "").split())
                published = (entry.findtext("a:published", "", ns) or "")[:10]
                authors = [a.findtext("a:name", "", ns) for a in entry.findall("a:author", ns)]
        except Exception:
            pass

    # 2. Try arXiv official HTML full text, then ar5iv fallback
    full_text_source = None
    full_text_chars = 0
    headings: list[str] = []
    snippets: list[str] = []
    for html_url in (f"https://arxiv.org/html/{arxiv_id}", f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}"):
        st_h, f_url, raw_h = _http_get(html_url)
        if st_h == 200 and len(raw_h) > 10000 and ("<article" in raw_h.lower() or "ltx_document" in raw_h.lower() or "<section" in raw_h.lower()):
            clean = _strip_html(raw_h)
            if len(clean) > 6000:
                full_text_source = f_url
                full_text_chars = len(clean)
                headings = _extract_headings(raw_h)
                snippets = _extract_snippets(clean, keywords)
                break

    level = "FULL_TEXT_HTML_VERIFIED" if full_text_source else ("ABSTRACT_AND_METADATA_VERIFIED" if title and summary else "UNVERIFIED_UNREACHABLE")
    return {
        "short_name": short_name,
        "arxiv_id": arxiv_id,
        "verification_level": level,
        "api_status": st_api,
        "title": title,
        "authors": authors,
        "published": published,
        "abstract": summary,
        "full_text_html_url": full_text_source,
        "full_text_chars": full_text_chars,
        "section_headings": headings,
        "method_and_limitation_excerpts": snippets,
    }


def fetch_web_record(short_name: str, url: str, keywords: tuple[str, ...]) -> dict:
    st, final_u, raw = _http_get(url)
    clean = _strip_html(raw) if st == 200 and raw else ""
    return {
        "short_name": short_name,
        "url": final_u,
        "http_status": st,
        "text_chars": len(clean),
        "headings": _extract_headings(raw) if raw else [],
        "excerpts": _extract_snippets(clean, keywords) if clean else [],
    }


def main() -> int:
    dirs = CP.make_run_dirs()
    arxiv_targets = [
        ("AlphaGeometry2", "2502.03544", ("DDAR", "knowledge sharing", "Gemini", "limitation", "84%", "non-constructive")),
        ("TongGeometry", "2412.10673", ("tree search", "value", "policy", "auxiliary", "limitation", "beam")),
        ("Geoint-R1", "2508.03173", ("Lean 4", "auxiliary", "solid", "reward", "limitation", "1,885")),
        ("SolidGeo", "2505.21177", ("3,113", "8 subcategories", "limitation", "error analysis", "spatial")),
        ("Hilbert-Geo", "2605.16385", ("Parse2Reason", "SolidFGeo2k", "CDL", "auxiliary", "limitation", "error analysis")),
        ("Omni-Geo", "2610.04280", ("GeoLib", "nested controller", "Source-UCB", "Action-PUCT", "SolidFGeo", "limitation")),
        ("NeSyGeo", "2505.17121", ("reverse search", "DSL", "forward", "limitation", "plane")),
        ("AGPT", "1711.07154", ("auxiliary construction", "branching", "pilot", "78", "limitation")),
        ("GeoGebra_Discovery_Context", "2201.07362", ("GeoGebra Discovery", "automated reasoning", "3D", "Gröbner", "Wu", "limitation")),
    ]
    records = []
    for name, aid, kws in arxiv_targets:
        rec = fetch_arxiv_record(name, aid, kws)
        print(f"FETCH_ARXIV {name} ({aid}): level={rec['verification_level']} chars={rec['full_text_chars']} headings={len(rec['section_headings'])}", flush=True)
        records.append(rec)

    web_targets = [
        ("AlphaGeometry_Nature_2024", "https://www.nature.com/articles/s41586-023-06747-5", ("DD", "AR", "auxiliary", "IMO-AG-30", "limitation")),
        ("iGeoTutor_IJCAI_2015", "https://www.ijcai.org/Proceedings/15/Papers/371.pdf", ("iGeoTutor", "human-readable")),
        ("Garrett_IJCAI_2016_LTR", "https://www.ijcai.org/Proceedings/16/Papers/440.pdf", ("learning to rank", "RankSVM")),
        ("Xu_Fern_Yoon_JMLR_2009", "https://jmlr.org/papers/v10/xu09b.html", ("linear ranking", "beam search", "planning")),
    ]
    web_records = []
    for name, url, kws in web_targets:
        wrec = fetch_web_record(name, url, kws)
        print(f"FETCH_WEB {name}: status={wrec['http_status']} chars={wrec['text_chars']}", flush=True)
        web_records.append(wrec)

    out = {
        "schema": "cpseq-primary-literature-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CP.RUN_ID,
        "arxiv_records": records,
        "web_records": web_records,
    }
    CP.write_json_clean(dirs["raw"] / "primary_literature_audit.json", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
