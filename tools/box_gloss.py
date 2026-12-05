#!/usr/bin/env python3
"""Spot-gloss masks for the Box Shelf.

The boxes print matte, like newsprint, with a spot gloss varnish on a few elements: the game title
on the cover, spine, top flap and the headline on the back, the press strip (the CMYK test strip
under the nameplate) and the two rules above and below the cover art. This script finds those
elements in each box's faces and writes a mask beside each face, <face>-gloss.png: white where the
varnish goes, transparent elsewhere. build.py hands the masks to the shelf when they exist.

Every box shares the print set's template (576 x 732 front and back, 120 x 732 spine, 576 x 120
top), so the elements sit in the same bands on every game; within a band only the inked pixels
are varnished, so the gloss follows the letters exactly.

Run it again after a box face changes:  python3 tools/box_gloss.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PAPER = np.array([250, 246, 236], float)


def ramp(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1)


def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


def save(alpha, path):
    alpha = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    rgba = np.zeros(alpha.shape + (4,), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = alpha
    Image.fromarray(rgba, "RGBA").save(path, optimize=True)


def ink_against(a, bg):
    """How far each pixel is from the background colour, 0 (background) to 1 (ink)."""
    return ramp(np.abs(a - bg).sum(2), 90, 260)


def front_mask(a):
    h, w, _ = a.shape
    sy = h / 732
    m = np.zeros((h, w))
    # The title: dark type between the category label and the top of the cover art.
    y0, y1 = round(156 * sy), round(255 * sy)
    m[y0:y1] = np.maximum(m[y0:y1], ink_against(a[y0:y1], PAPER))
    # The press strip: the row of colour patches between the two register marks.
    y0, y1 = round(97 * sy), round(107 * sy)
    # Some patches are pale tints, so any visible ink counts here.
    band = ramp(np.abs(a[y0:y1] - PAPER).sum(2), 25, 80)
    band[:, : round(44 * w / 576)] = 0
    band[:, round(532 * w / 576):] = 0
    m[y0:y1] = np.maximum(m[y0:y1], band)
    # The rules above and below the art: the rows that run one flat colour edge to edge.
    for lo, hi in ((240, 275), (640, 670)):
        for y in range(round(lo * sy), round(hi * sy)):
            row = a[y, round(w * .07): round(w * .93)]
            if row.std(0).mean() < 12 and np.abs(row.mean(0) - PAPER).sum() > 60:
                m[y] = 1
    return m


def back_mask(a):
    h, w, _ = a.shape
    sy = h / 732
    m = np.zeros((h, w))
    # The headline: the big two-line deck under The Games Desk, above the body copy.
    y0, y1 = round(90 * sy), round(232 * sy)
    x0, x1 = round(20 * w / 576), round(560 * w / 576)
    m[y0:y1, x0:x1] = ramp(255 - a[y0:y1, x0:x1].mean(2), 120, 200)
    return m


def spine_mask(a):
    h, w, _ = a.shape
    bg = np.median(a.reshape(-1, 3), 0)
    m = np.zeros((h, w))
    # The title runs down the wide column; the small "The Color Pages" column beside it stays matte.
    y0, y1 = round(80 * h / 732), round(610 * h / 732)
    x0, x1 = round(14 * w / 120), round(74 * w / 120)
    m[y0:y1, x0:x1] = ink_against(a[y0:y1, x0:x1], bg)
    return m


def top_mask(a):
    h, w, _ = a.shape
    bg = np.median(a.reshape(-1, 3), 0)
    m = np.zeros((h, w))
    # The title, left of the rule that sets off GBC.
    x0, x1 = round(10 * w / 576), round(462 * w / 576)
    m[:, x0:x1] = ink_against(a[:, x0:x1], bg)
    return m


MASKS = {"front": front_mask, "back": back_mask, "spine-left": spine_mask, "top": top_mask}


def box_dirs():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build", ROOT / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    import json
    games = json.loads((ROOT / "data/games.json").read_text())["games"]
    return [ROOT / d for d in (build.box_dir(g) for g in games) if d]


def main():
    for d in box_dirs():
        for face, fn in MASKS.items():
            src = d / f"{face}.webp"
            if src.exists():
                save(fn(load(src)), d / f"{face}-gloss.png")
                print("wrote", (d / f"{face}-gloss.png").relative_to(ROOT))


if __name__ == "__main__":
    main()
