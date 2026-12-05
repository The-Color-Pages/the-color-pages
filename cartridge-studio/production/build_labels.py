"""Build the six Color Pages cartridge labels from the original unlettered plates.

Requires ReportLab, Pillow and Poppler's pdftoppm. Run with --source-root to
select the folder holding the-color-pages-box-art and the-color-pages-special-features.
"""
import argparse
import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas


STUDIO = Path(__file__).resolve().parent.parent
DEFAULT_SOURCES = STUDIO.parent.parent / "codex-modretro-crossword"
WIDTH, HEIGHT, BLEED, RADIUS = 42, 36, 2, 2
RAIL, TITLE_TOP = 6.8, 26.75
BOX_LINE = "the-color-pages-box-art"
FEATURES_LINE = "the-color-pages-special-features"
TRIM_DPI = 762  # 30 pixels per mm
ART_ANCHOR = {
    "inkspring": (.65, .1), "prism-sudoku": (.55, .45),
    "honey-tilt": (.5, .60), "cypher-grid-zero": (.48, .42),
    "lefty-taxi": (.46, .65), "excitebird": (.45, .25),
}


def load_layout_module(folder):
    source = folder / "production/build_boxes.py"
    spec = importlib.util.spec_from_file_location("color_pages_boxes", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def draw_plate(p, path, bottom, anchor):
    """Keep the illustration inside trim, then reflect only its edges into bleed."""
    c = p.canvas
    w, h = WIDTH - RAIL, bottom
    with Image.open(path) as im:
        scale = max(w / im.width, h / im.height)
        iw, ih = im.width * scale, im.height * scale
    x = RAIL - (iw - w) * anchor[0]
    y = -(ih - h) * anchor[1]
    image_x, image_y = p.point(x, y + ih)
    right, top = p.point(WIDTH, 0)
    # Each pass shares the same image resource in the PDF.
    for clip_x, clip_y, clip_w, clip_h, flip_x, flip_y in (
        (RAIL, 0, w, h, False, False),
        (WIDTH, 0, BLEED, h, True, False),
        (RAIL, -BLEED, w, BLEED, False, True),
        (WIDTH, -BLEED, BLEED, BLEED, True, True),
    ):
        c.saveState()
        p.clip(clip_x, clip_y, clip_w, clip_h)
        if flip_x:
            c.translate(2 * right, 0)
            c.scale(-1, 1)
        if flip_y:
            c.translate(0, 2 * top)
            c.scale(1, -1)
        c.drawImage(str(path), image_x, image_y, iw * mm, ih * mm)
        c.restoreState()


def draw_label(layout, features, p, slug, game, plate, special):
    c = p.canvas
    p.box(-BLEED, -BLEED, WIDTH + 2 * BLEED, HEIGHT + 2 * BLEED, layout.PAPER)
    plate_bottom = TITLE_TOP - 3.55 if special else TITLE_TOP
    draw_plate(p, plate, plate_bottom, ART_ANCHOR[slug])

    # The publisher reads bottom to top along the spine of the label.
    logo_width = 29.3
    master_width = pdfmetrics.stringWidth("The Color Pages", "Mast", 26.5) / mm
    c.saveState()
    c.translate(*p.point(5.52, (HEIGHT + logo_width) / 2))
    c.rotate(90)
    factor = logo_width / master_width
    c.scale(factor, factor)
    layout.masthead(layout.Panel(c, 0, 0), 0, 0, 26.5)
    c.restoreState()
    for i, color in enumerate(layout.BAR):
        p.box(1.50, (HEIGHT - logo_width) / 2 + i * logo_width / 12,
              .34, logo_width / 12, color)
    p.box(RAIL - .14, -BLEED, .16, HEIGHT + 2 * BLEED, layout.BLACK)

    ink = game["ink"]
    foreground = game.get("ink_text", layout.PAPER if ink == layout.BLACK else layout.BLACK)
    if special:
        p.box(RAIL, plate_bottom, WIDTH + BLEED - RAIL, 3.55, layout.BLACK)
        p.box(RAIL, plate_bottom, 4.1, 3.55, ink)
        features.feature_star(p, RAIL + 2.05, plate_bottom + 1.77, 1.03, foreground)
        p.type(RAIL + 5.25, plate_bottom + 2.45, "SPECIAL FEATURES", "Label", 5.4,
               layout.PAPER, tracking=.34)
    p.box(RAIL, TITLE_TOP, WIDTH + BLEED - RAIL, HEIGHT + BLEED - TITLE_TOP, ink)
    p.box(RAIL, TITLE_TOP, WIDTH + BLEED - RAIL, .16, layout.BLACK)
    title_size = layout.fit(game["title"], "Headline", 18.25, WIDTH - RAIL - 3.55)
    p.type(RAIL + 1.6, 33.15, game["title"], "Headline", title_size, foreground)


def build_single(layout, features, out, slug, game, plate, special):
    media = ((WIDTH + 2 * BLEED) * mm, (HEIGHT + 2 * BLEED) * mm)
    trim = tuple(n * mm for n in (BLEED, BLEED, WIDTH + BLEED, HEIGHT + BLEED))
    path = out / (slug + ".pdf")
    c = Canvas(str(path), pagesize=media, trimBox=trim, bleedBox=(0, 0, *media),
               initialFontName="Mast", pageCompression=1)
    c.setTitle(game["title"] + " | The Color Pages | Cartridge label")
    c.setAuthor("The Color Pages")
    c.setSubject("42 × 36 mm trim, 2 mm corner radius, 2 mm bleed and 1.5 mm safe area")
    draw_label(layout, features, layout.Panel(c, BLEED, HEIGHT + BLEED),
               slug, game, plate, special)
    c.showPage()
    c.save()
    subprocess.run(["pdftoppm", "-singlefile", "-png", "-r", str(TRIM_DPI),
                    "-x", "60", "-y", "60", "-W", "1260", "-H", "1080",
                    str(path), str(out / slug)], check=True)


def six_up(layout, features, out, entries, temp):
    """Actual-size proof with rounded corners, measured from the outside of trim."""
    path = out / "six-label-proof.pdf"
    c = Canvas(str(path), pagesize=letter, initialFontName="Mast", pageCompression=1)
    c.setTitle("The Color Pages | Cartridge labels at actual size")
    c.setAuthor("The Color Pages")
    page_w, page_h = [value / mm for value in letter]
    sheet = layout.Panel(c, 0, page_h)
    layout.masthead(sheet, 23, 24, 21)
    sheet.type(page_w - 23, 22.6, "CARTRIDGE STUDIO", "Label", 8, align="right", tracking=.5)
    sheet.line(23, 29, page_w - 23, 29, weight=.34)
    sheet.type(23, 46, "Cartridge labels", "Headline", 26)
    sheet.type(23, 55, "Print at 100% to see the artwork at its intended size.", "Text", 11)
    for index, (slug, game, plate, special) in enumerate(entries):
        # The proof keeps its vector lettering. A 600+ ppi plate keeps its
        # six-image PDF small enough to share and send to a desktop printer.
        proof_plate = temp / (slug + ".jpg")
        with Image.open(plate) as im:
            image = im.convert("RGB")
            image.thumbnail((980, 780), Image.Resampling.LANCZOS)
            image.save(proof_plate, "JPEG", quality=94, subsampling=0)
        x, y = (37 if index % 2 == 0 else 126), 69 + (index // 2) * 55
        p = layout.Panel(c, x, page_h - y)
        c.saveState()
        cut = c.beginPath()
        cut.roundRect(*p.point(0, HEIGHT), WIDTH * mm, HEIGHT * mm, RADIUS * mm)
        c.clipPath(cut, fill=0, stroke=0)
        draw_label(layout, features, p, slug, game, proof_plate, special)
        c.restoreState()
        sheet.type(x + WIDTH / 2, y + HEIGHT + 6.2, game["title"], "Text", 10, align="center")
    y = 237
    sheet.line(23, y, page_w - 23, y, weight=.30)
    sheet.type(23, y + 8.5, "42 × 36 mm trim  ·  2 mm corner radius", "Label", 8.7)
    sheet.type(23, y + 15, "Each label PDF includes 2 mm of bleed on every edge.", "Text", 10)
    x = page_w - 73
    sheet.line(x, y + 9, x + 50, y + 9)
    for tick in range(6):
        sheet.line(x + tick * 10, y + 7.8, x + tick * 10, y + 9)
    sheet.type(x + 25, y + 15, "50 mm print check", "Text", 9, align="center")
    c.showPage()
    c.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCES)
    parser.add_argument("--output", type=Path, default=STUDIO / "labels")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    common = load_layout_module(args.source_root / BOX_LINE)
    features = load_layout_module(args.source_root / FEATURES_LINE)
    entries = []
    for line in (BOX_LINE, FEATURES_LINE):
        source = args.source_root / line / "production"
        for slug, game in json.loads((source / "games.json").read_text()).items():
            entry = (slug, game, source / "plates" / (slug + ".png"), line == FEATURES_LINE)
            build_single(common, features, args.output, *entry)
            entries.append(entry)
    with tempfile.TemporaryDirectory() as temporary:
        six_up(common, features, args.output, entries, Path(temporary))


if __name__ == "__main__":
    main()
