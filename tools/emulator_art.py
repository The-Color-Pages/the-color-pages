"""Build a game's emulator-library artwork ZIP and the two web previews."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


def package_game(slug):
    games = json.loads((ROOT / "data/games.json").read_text())["games"]
    game = next((g for g in games if g["slug"] == slug and g.get("emulator_art")), None)
    if game is None:
        raise ValueError(f"No emulator artwork configured for {slug}")
    art = game["emulator_art"]
    illustration = ROOT / art["cover"]
    masters = illustration.parent
    cart = masters / "cartridge"
    png_name = art["rom_stem"] + ".png"
    images = {
        "Box Front": ROOT / art["box"],
        "3D Box": masters / f"{slug}-box.png",
        "Illustration": illustration,
        "Clear Cartridge": cart / f"{slug}-clear.png",
        "Opaque Cartridge": cart / f"{slug}-opaque.png",
    }
    previews = (
        (illustration, game["cover"]),
        (cart / f"{slug}-cartridges.png", art["preview"]),
    )
    for source, preview in previews:
        dest = ROOT / preview["src"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(source) as image:
            image.thumbnail((preview["width"], preview["height"]), Image.Resampling.LANCZOS)
            image.convert("RGB").save(dest, quality=88, method=6)
    instructions = f"""{game["title"]}
The Color Pages / Special Features
{art["edition"]}

Choose one of the five images as the artwork for {game["title"]} in your emulator library.
Box Front is the portrait cover. Both cartridge PNGs have transparent backgrounds.
Each folder contains {png_name} so you can switch images without renaming them.
If your library matches artwork by filename, use the same base name as your ROM.
"""
    destination = ROOT / art["pack"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w", ZIP_STORED) as bundle:
        for style, png in images.items():
            bundle.writestr(ZipInfo(f"{style}/{png_name}"), png.read_bytes())
        bundle.writestr(ZipInfo("Read me.txt"), instructions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", help="Game slug in data/games.json")
    package_game(parser.parse_args().slug)
