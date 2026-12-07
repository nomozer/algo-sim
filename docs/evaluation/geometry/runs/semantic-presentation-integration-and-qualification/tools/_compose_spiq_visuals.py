# -*- coding: utf-8 -*-
"""Compose SPIQ 11-state Chromium verification contact sheets inside <=20 MiB PNG budget."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
    ):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _compose_sheet(
    tiles: list[tuple[Path, str]],
    out_path: Path,
    *,
    cols: int,
    rows: int,
    header_title: str,
    tile_w: int = 720,
    tile_h: int = 480,
) -> Path:
    font_hdr = _load_font(19)
    font_lbl = _load_font(15)
    pad = 12
    hdr_h = 40
    cap_h = 28
    cell_w = tile_w
    cell_h = tile_h + cap_h
    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = hdr_h + pad + rows * (cell_h + pad)
    sheet = Image.new("RGB", (canvas_w, canvas_h), (245, 247, 250))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([(0, 0), (canvas_w, hdr_h)], fill=(20, 32, 54))
    draw.text((pad, 9), header_title, fill=(244, 248, 255), font=font_hdr)

    for idx, (img_path, caption) in enumerate(tiles[: cols * rows]):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = hdr_h + pad + r * (cell_h + pad)
        draw.rectangle([(x0 - 1, y0 - 1), (x0 + cell_w + 1, y0 + cell_h + 1)], outline=(194, 203, 216), width=1, fill=(255, 255, 255))
        with Image.open(img_path) as im:
            im_rgb = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            sheet.paste(im_rgb, (x0, y0))
        draw.rectangle([(x0, y0 + tile_h), (x0 + cell_w, y0 + cell_h)], fill=(235, 240, 248))
        draw.text((x0 + 8, y0 + tile_h + 5), caption[:95], fill=(22, 30, 46), font=font_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path


def main() -> int:
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    raw_dir = Path(spec["raw_dir"])
    vis_dir = Path(spec["visual_dir"])
    vis_dir.mkdir(parents=True, exist_ok=True)
    for old_png in vis_dir.glob("*.png"):
        old_png.unlink()

    outputs: list[dict[str, Any]] = []
    total_bytes = 0
    for item in spec["items"]:
        out_name = str(item["out_name"])
        out_path = vis_dir / out_name
        tiles = [(raw_dir / t["src"], str(t["caption"])) for t in item["tiles"]]
        cols = int(item.get("cols", min(len(tiles), 2)))
        rows = int(item.get("rows", (len(tiles) + cols - 1) // cols))
        _compose_sheet(
            tiles,
            out_path,
            cols=cols,
            rows=rows,
            header_title=str(item["header"]),
            tile_w=int(item.get("tile_w", 680)),
            tile_h=int(item.get("tile_h", 450)),
        )
        sz = out_path.stat().st_size
        total_bytes += sz
        outputs.append({
            "file": f"visual/{out_name}",
            "state_id": item["state_id"],
            "category": item["category"],
            "caption": item["note"],
            "bytes": sz,
            "sha256": _sha256(out_path),
        })

    assert len(outputs) <= 24, f"PNG count {len(outputs)} exceeds budget 24"
    assert total_bytes <= 20 * 1024 * 1024, f"Total PNG bytes {total_bytes} exceeds 20 MiB"
    print(json.dumps({"png_count": len(outputs), "total_bytes": total_bytes, "outputs": outputs}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
