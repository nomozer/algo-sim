# -*- coding: utf-8 -*-
"""Compose GACLQ curated high-res PNGs & contact sheets within strict <= 20 PNG / < 20.0 MiB budget."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

from PIL import Image, ImageDraw, ImageFont

MAX_CURATED_PNGS = 20
MAX_TOTAL_MIB = 20.0


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    windir = Path(os.environ.get("WINDIR") or os.environ.get("SystemRoot") or "/Windows")
    fonts_dir = windir / "Fonts"
    for fname in ("segoeui.ttf", "arial.ttf", "tahoma.ttf"):
        try:
            return ImageFont.truetype(str(fonts_dir / fname), size)
        except Exception:
            continue
    return ImageFont.load_default()


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _make_grid(
    tiles: list[tuple[Path, str]],
    out_path: Path,
    *,
    cols: int,
    rows: int,
    header_title: str,
    tile_w: int = 760,
    tile_h: int = 475,
) -> Path:
    font_hdr = _load_font(20)
    font_lbl = _load_font(15)
    pad = 14
    hdr_h = 42
    cap_h = 30
    cell_w = tile_w
    cell_h = tile_h + cap_h
    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = hdr_h + pad + rows * (cell_h + pad)
    sheet = Image.new("RGB", (canvas_w, canvas_h), (246, 248, 251))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([(0, 0), (canvas_w, hdr_h)], fill=(22, 34, 56))
    draw.text((pad, 9), header_title, fill=(245, 248, 255), font=font_hdr)

    for idx, (img_path, caption) in enumerate(tiles[: cols * rows]):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        draw.rectangle(
            [(x0 - 1, y0 - 1), (x0 + cell_w + 1, y0 + cell_h + 1)],
            outline=(196, 205, 218),
            width=1,
            fill=(255, 255, 255),
        )
        with Image.open(img_path) as im:
            im_rgb = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            sheet.paste(im_rgb, (x0, y0))
        draw.rectangle([(x0, y0 + tile_h), (x0 + cell_w, y0 + cell_h)], fill=(236, 241, 248))
        draw.text((x0 + 8, y0 + tile_h + 5), caption[:95], fill=(20, 30, 48), font=font_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path


def _copy_hires(src: Path, dst: Path) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im.convert("RGB").save(dst, format="PNG", optimize=True, compress_level=9)
    return dst


def main() -> int:
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    raw_dir = Path(spec["raw_dir"])
    vis_dir = Path(spec["visual_dir"])
    items_spec = list(spec["items"])
    if len(items_spec) > MAX_CURATED_PNGS:
        raise ValueError(f"Curated PNG count {len(items_spec)} exceeds budget {MAX_CURATED_PNGS}")

    if vis_dir.exists():
        for p in vis_dir.glob("*.png"):
            p.unlink()
    vis_dir.mkdir(parents=True, exist_ok=True)

    outputs: list[dict[str, Any]] = []
    for item in items_spec:
        out_name = str(item["out_name"])
        out_path = vis_dir / out_name
        kind = str(item["kind"])
        if kind == "hires":
            _copy_hires(raw_dir / item["src"], out_path)
        elif kind == "grid":
            tiles = [(raw_dir / t["src"], str(t["caption"])) for t in item["tiles"]]
            _make_grid(
                tiles,
                out_path,
                cols=int(item.get("cols", 2)),
                rows=int(item.get("rows", 2)),
                header_title=str(item.get("header", out_name)),
                tile_w=int(item.get("tile_w", 760)),
                tile_h=int(item.get("tile_h", 475)),
            )
        else:
            raise ValueError(f"Unknown compose kind: {kind}")

        size_bytes = out_path.stat().st_size
        with Image.open(out_path) as im:
            w, h = im.size
        outputs.append({
            "file": f"visual/{out_name}",
            "kind": kind,
            "width": w,
            "height": h,
            "bytes": size_bytes,
            "sha256": _sha256(out_path),
            "tag": str(item.get("tag", "")),
            "category": str(item.get("category", "")),
            "case_ids": list(item.get("case_ids") or ()),
            "note": str(item.get("note", "")),
        })

    total_bytes = sum(x["bytes"] for x in outputs)
    total_mib = round(total_bytes / (1024 * 1024), 3)
    if total_mib >= MAX_TOTAL_MIB:
        raise ValueError(f"Curated visual footprint {total_mib} MiB exceeds {MAX_TOTAL_MIB} MiB limit")

    print(
        json.dumps(
            {
                "count": len(outputs),
                "total_bytes": total_bytes,
                "total_mib": total_mib,
                "items": outputs,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
