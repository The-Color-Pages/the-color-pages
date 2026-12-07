#!/usr/bin/env python3
"""Smaller copies of the paper's big pictures, so a page doesn't download a full-size picture to show it
in a column a third as wide.

Each copy is a WebP written beside its picture, named for its width: `cover-art.jpg` gets
`cover-art.800.webp`. build.py prints the copy wherever the picture runs small and keeps the original
for downloads and full-width use; with no copy it falls back to the original. Pixel art is never
resized here, so no pixel is resampled.

  800px  cover art and smooth story pictures (game page Plate 1, B1, the Weekend Feature archive, S1)
  480px  box art in the game page sidebar and on Box Scores (the PNG stays the emulator download)
  300px  the 3D box on the front page's box cards
   96px  the front and back faces of the shelf boxes, which show only as a sliver until taken down

Run it again after a picture changes:  python3 tools/make_thumbs.py
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  (for BOX_DIRS and the game data)


def make(src, width, quality=82):
    path = ROOT / src
    if not path.exists() or path.suffix == ".gif":
        return
    out = path.with_name(f"{path.stem}.{width}.webp")
    with Image.open(path) as im:
        if im.width <= width:
            return
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        im.save(out, "WEBP", quality=quality, method=6)
    print(f"{out.relative_to(ROOT)}  {path.stat().st_size // 1024}K -> {out.stat().st_size // 1024}K")


def main():
    data = json.loads((ROOT / "data" / "games.json").read_text(encoding="utf-8"))
    for g in data["games"]:
        for f in (g["cover"], g["figure"]):
            if f.get("smooth"):
                make(f["src"], 800)
        make(g.get("emulator_art", {}).get("box_preview", build.art_png(g, "box")), 480)
        make(f'assets/{g["cover"]["src"].split("/")[1]}/box-3d.webp', 300)
        d = build.box_dir(g)
        if d:
            for face in ("front", "back"):
                make(f"{d}/{face}.webp", 96, quality=70)
    for story in data["feature"]["stories"]:
        for f in (story["hero"], story.get("banner")):
            if f and f.get("smooth"):
                make(f["src"], 800)


if __name__ == "__main__":
    main()
