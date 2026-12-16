# -*- coding: utf-8 -*-
"""Compose CPPFV curated high-res images & 2x2 / 3x2 contact sheets within <=24 PNG / <20 MiB budget."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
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
        draw.rectangle([(x0 - 1, y0 - 1), (x0 + cell_w + 1, y0 + cell_h + 1)], outline=(196, 205, 218), width=1, fill=(255, 255, 255))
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
    if vis_dir.exists():
        for p in vis_dir.glob("*.png"):
            p.unlink()
    vis_dir.mkdir(parents=True, exist_ok=True)

    outputs: list[dict[str, Any]] = []
    for item in spec["items"]:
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
                cols=int(item["cols"]),
                rows=int(item["rows"]),
                header_title=str(item["header"]),
                tile_w=int(item.get("tile_w") or 760),
                tile_h=int(item.get("tile_h") or 475),
            )
        else:
            raise ValueError(f"Unsupported item kind: {kind}")

        with Image.open(out_path) as im:
            w, h = im.size
        outputs.append({
            "file": f"visual/{out_name}",
            "tag": item["tag"],
            "category": item["category"],
            "case_ids": item["case_ids"],
            "note": item["note"],
            "width": w,
            "height": h,
            "bytes": out_path.stat().st_size,
            "sha256": _sha256(out_path),
        })

    total_bytes = sum(x["bytes"] for x in outputs)
    assert len(outputs) <= 24, f"Too many visual PNGs: {len(outputs)} > 24"
    assert total_bytes < 20 * 1024 * 1024, f"visual/ too large: {total_bytes} bytes"
    print(json.dumps({
        "ok": True,
        "count": len(outputs),
        "total_bytes": total_bytes,
        "total_mib": round(total_bytes / (1024 * 1024), 3),
        "items": outputs,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
