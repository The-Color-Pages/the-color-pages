"""Build the cartridge collection gallery and print guide from the finished artwork."""
import argparse
import io
import json
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen.canvas import Canvas

from build_labels import BOX_LINE, DEFAULT_SOURCES, STUDIO, load_layout_module
from editions import edition


PAPER = "#faf6ec"
INK = "#161616"
MUTED = "#57534c"
HAIR = "#b8b2a9"
W, H = letter
MARGIN = 36
RIGHT = W - MARGIN
LIVE = RIGHT - MARGIN
GUTTER = 13
COL = (LIVE - 2 * GUTTER) / 3
ROUNDED = 2 * mm


def write(c, x, y, value, face, size, color=INK, right=False):
    c.setFillColor(HexColor(color))
    c.setFont(face, size)
    draw = c.drawRightString if right else c.drawString
    draw(x, H - y, value)


def line(c, x1, y, x2, weight=.6, color=HAIR):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(weight)
    c.line(x1, H - y, x2, H - y)


def box(c, x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def paragraph(c, x, y, width, value, size=10.5, leading=14):
    for row in simpleSplit(value, "Text", size, width):
        write(c, x, y, row, "Text", size)
        y += leading
    return y


def page_header(c, house, title, subhead):
    box(c, 0, 0, W, H, PAPER)
    house.masthead(house.Panel(c, 0, H / mm), MARGIN / mm, 44 / mm, 22)
    write(c, RIGHT, 41, "CARTRIDGE STUDIO", "Label", 8.4, right=True)
    line(c, MARGIN, 56, RIGHT, 1.1, INK)
    write(c, MARGIN, 94.5, title, "Headline", 31.5)
    write(c, MARGIN, 116.5, subhead, "Italic", 12.6)


def page_footer(c, page, name):
    line(c, MARGIN, 748, RIGHT, .8, INK)
    write(c, MARGIN, 765, name, "Label", 7.6, MUTED)
    write(c, RIGHT, 765, f"{page} / 2", "Label", 7.6, MUTED, right=True)
    c.showPage()


def image_resource(im, max_width, quality=92):
    """Keep PDF proofs small; original full-resolution assets ship separately."""
    im = im.convert("RGB")
    im.thumbnail((max_width, max_width * 2), Image.Resampling.LANCZOS)
    data = io.BytesIO()
    im.save(data, "JPEG", quality=quality, subsampling=0)
    data.seek(0)
    return ImageReader(data)


def hero(root, slug):
    """Use one crop on the fixed studio camera so all cases remain at one scale."""
    with Image.open(root / "renders" / (slug + "-front.png")) as original:
        w, h = original.size
        crop = tuple(round(v) for v in (.053 * w, .053 * h, .947 * w, .946 * h))
        return original.crop(crop).convert("RGB")


def gallery(root, editions):
    # Fine paper dividers keep the six independent studio sweeps distinct.
    cell_width = 680
    gap, margin = 5, 4
    tiles = []
    for slug in editions:
        image = hero(root, slug)
        height = round(image.height * cell_width / image.width)
        tiles.append(image.resize((cell_width, height), Image.Resampling.LANCZOS))
    cell_height = tiles[0].height
    if any(tile.height != cell_height for tile in tiles):
        raise ValueError("Front studio renders must share their framing and aspect ratio")
    canvas = Image.new("RGB", (3 * cell_width + 2 * gap + 2 * margin,
                              2 * cell_height + gap + 2 * margin), PAPER)
    for index, image in enumerate(tiles):
        x = margin + (index % 3) * (cell_width + gap)
        y = margin + (index // 3) * (cell_height + gap)
        canvas.paste(image, (x, y))
    canvas.save(root / "collection-preview.jpg", quality=94, subsampling=0, optimize=True)


def collection_page(c, root, house, editions):
    page_header(c, house, "The cartridge collection",
                "Clear editions reveal the board specified by each build. Every game also has an opaque finish.")
    for i, (slug, spec) in enumerate(editions.items()):
        x = MARGIN + (COL + GUTTER) * (i % 3)
        y = 136 + (i // 3) * 292
        im = hero(root, slug)
        height = COL * im.height / im.width
        c.drawImage(image_resource(im, 800), x, H - y - height, COL, height)
        strip = y + height + 12.5
        hardware = spec["hardware"]
        line_name = spec["series"].upper()
        if hardware:
            line_name += "   /   " + hardware["mapper"].upper()
        write(c, x, strip, line_name, "Label", 6.7, MUTED)
        write(c, x, strip + 19, spec["title"], "Headline", 15.5)
        box(c, x, strip + 26.8, 8, 8, spec["shell"])
        write(c, x + 12, strip + 34, spec["finish"], "Italic", 12)
        paragraph(c, x, strip + 49, COL, spec["description"], 9.3, 11.6)
    page_footer(c, 1, "SHELL FINISHES")


def label_specimens(c, root, editions):
    sw, sh = 42 * mm, 36 * mm
    for i, slug in enumerate(editions):
        x = MARGIN + (COL + GUTTER) * (i % 3) + (COL - sw) / 2
        y = 136 + (i // 3) * (sh + 12)
        with Image.open(root / "labels" / (slug + ".png")) as im:
            data = image_resource(im, 840, quality=95)
        c.saveState()
        clip = c.beginPath()
        clip.roundRect(x, H - y - sh, sw, sh, ROUNDED)
        c.clipPath(clip, fill=0, stroke=0)
        c.drawImage(data, x, H - y - sh, sw, sh)
        c.restoreState()
        c.setLineWidth(.35)
        c.setStrokeColor(HexColor(HAIR))
        c.roundRect(x, H - y - sh, sw, sh, ROUNDED, stroke=1, fill=0)


def standards_page(c, root, house, editions):
    page_header(c, house, "The cartridge label",
                "Print this page at 100% to see the six labels at their designed size.")
    label_specimens(c, root, editions)
    gutter = 24
    half = (LIVE - gutter) / 2
    second = MARGIN + half + gutter
    for x, title in ((MARGIN, "Print & placement"), (second, "The publisher rail")):
        line(c, x, 374, x + half, 1, INK)
        write(c, x, 396.5, title, "Headline", 17)
    y = paragraph(c, MARGIN, 418, half, "Center the 42 × 36 mm label in the front recess. Use 2 mm rounded corners and keep type 1.5 mm inside trim. Each individual PDF carries 2 mm of bleed on all sides.")
    paragraph(c, MARGIN, y + 7, half, "These are concept dimensions. Check a paper proof against the intended shell before cutting or ordering adhesive stock.")
    y = paragraph(c, second, 418, half, "The multicolor UnifrakturCook masthead reads up the cream rail beside the twelve-swatch press strip. The game title reads across the foot in Playfair Display Black on the game’s ink color.")
    paragraph(c, second, y + 7, half, "Reserve the black Special Features ribbon and eight-point star for Lefty Taxi and Excitebird. Set the series name in Libre Franklin.")
    line(c, MARGIN, 556, RIGHT, .9, INK)
    write(c, MARGIN, 579, "Using the artwork", "Headline", 18)
    uses = (
        ("PRINT", "The individual label PDFs have vector type and a trim box. The six-label proof includes a 50 mm scale check."),
        ("DIGITAL STILLS", "Use the front and back PNG renders for product views. The separate 1260 × 1080 PNGs provide the flat label artwork."),
        ("3D MODELS", "Use a game’s GLB for an interactive viewer. The Blender collection holds all six assembled cartridges and their material settings."),
    )
    for i, (name, detail) in enumerate(uses):
        x = MARGIN + i * (COL + GUTTER)
        write(c, x, 603, name, "Label", 7.8, MUTED)
        paragraph(c, x, 620, COL, detail, 10.1, 13.3)
    line(c, MARGIN, 700, MARGIN + 50 * mm, .75, INK)
    c.setLineWidth(.75)
    c.setStrokeColor(HexColor(INK))
    for i in range(6):
        x = MARGIN + i * 10 * mm
        c.line(x, H - 700, x, H - (696 if i in (0, 5) else 698))
    write(c, MARGIN, 715.5, "50 mm print check", "Text", 9.2, MUTED)
    page_footer(c, 2, "LABEL STANDARDS & OUTPUT")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=STUDIO)
    parser.add_argument("--source-root", type=Path, default=DEFAULT_SOURCES)
    args = parser.parse_args()
    editions = {slug: edition(slug) for slug in json.loads((args.root / "production/finishes.json").read_text())}
    house = load_layout_module(args.source_root / BOX_LINE)
    gallery(args.root, editions)
    c = Canvas(str(args.root / "cartridge-brand-guide.pdf"), pagesize=letter,
               initialFontName="Mast", pageCompression=1)
    c.setTitle("The Color Pages | Cartridge Studio | Brand guide")
    c.setAuthor("The Color Pages")
    collection_page(c, args.root, house, editions)
    standards_page(c, args.root, house, editions)
    c.save()


if __name__ == "__main__":
    main()
