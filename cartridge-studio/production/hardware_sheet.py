"""Lay out the three cartridge inspection views on a single publication plate."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from editions import FINISHES, PRODUCTION, edition


def build(fonts):
    root = PRODUCTION.parent
    paper, ink, fine = "#f9f5ea", "#24211f", "#a9a298"
    sheet = Image.new("RGB", (1800, 1570), paper)
    draw = ImageDraw.Draw(sheet)

    def face(filename, size):
        return ImageFont.truetype(str(fonts / (filename + ".ttf")), size)

    mast = face("UnifrakturCook-Bold", 42)
    headline = face("PlayfairDisplay-Black", 68)
    title = face("PlayfairDisplay-ExtraBold", 35)
    label = face("LibreFranklin-Bold", 20)
    sub = face("SourceSerif4-Regular", 24)
    draw.text((64, 26), "The Color Pages", fill=ink, font=mast)
    draw.text((1736, 48), "CARTRIDGE STUDIO", fill=ink, font=label, anchor="rm")
    draw.line((64, 90, 1736, 90), fill=ink, width=3)
    draw.text((60, 93), "Inside the cartridges", fill=ink, font=headline)
    draw.text((65, 193), "Six shelf editions in clear and opaque plastic, with their circuit boards.", fill=ink, font=sub)
    for index, slug in enumerate(FINISHES):
        spec = edition(slug)
        hardware = spec["hardware"]
        x, y = 65 + (index % 2) * 860, 259 + (index // 2) * 427
        draw.line((x, y, x+808, y), fill=fine, width=2)
        draw.text((x, y+10), spec["title"], fill=ink, font=title)
        draw.text((x+808, y+40), hardware["mapper"].upper() if hardware else "Unspecified",
                  fill=ink, font=label, anchor="rs")
        for column, (folder, caption) in enumerate((("", "Clear"), ("opaque", "Opaque"), ("boards", "Board"))):
            if not hardware and column != 1:
                continue
            with Image.open(root / "web" / (folder if hardware else "") / (slug + ".webp")) as image:
                cutout = image.convert("RGBA")
            cutout = cutout.crop(cutout.getchannel("A").getbbox())
            cutout.thumbnail((230, 272), Image.Resampling.LANCZOS)
            center = x + 132 + 268 * column
            sheet.paste(cutout, (center-cutout.width//2, y+350-cutout.height), cutout)
            draw.text((center, y+382), caption, fill=ink, font=label, anchor="ms")
    sheet.save(root / "hardware-collection.jpg", quality=93, subsampling=0, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True, help="Font folder from the original box-art pack")
    build(parser.parse_args().fonts)
