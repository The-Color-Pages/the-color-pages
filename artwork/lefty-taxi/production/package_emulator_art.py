"""Package the blue RX edition artwork for the Lefty Taxi game page."""
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

from PIL import Image


game = Path(__file__).resolve().parents[1]
art = game / "rx-oval-light"
cart = art / "cartridge"
destination = game.parents[1] / "assets/lefty-taxi/blue-rx"
images = {
    "Box Front": art / "lefty-taxi-cover.png",
    "3D Box": art / "lefty-taxi-box.png",
    "Illustration": art / "illustration.png",
    "Clear Cartridge": cart / "lefty-taxi-clear.png",
    "Opaque Cartridge": cart / "lefty-taxi-opaque.png",
}
instructions = """Lefty Taxi
The Color Pages / Special Features
Blue RX edition

Choose one of the five images as the artwork for Lefty Taxi in your emulator library.
Box Front is the portrait cover. Both cartridge PNGs have transparent backgrounds.
Each folder contains Lefty-Taxi.png so you can switch images without renaming them.
If your library matches artwork by filename, use the same base name as your ROM.
"""

if __name__ == "__main__":
    destination.mkdir(parents=True, exist_ok=True)
    with Image.open(art / "illustration.png") as cover:
        cover.thumbnail((960, 640), Image.Resampling.LANCZOS)
        cover.save(destination / "cover.webp", quality=88, method=6)
    with Image.open(cart / "lefty-taxi-cartridges.png") as pair:
        pair.thumbnail((1030, 590), Image.Resampling.LANCZOS)
        pair.convert("RGB").save(destination / "cartridges.webp", quality=88, method=6)
    with ZipFile(destination / "Lefty-Taxi-artwork.zip", "w", ZIP_STORED) as bundle:
        for style, png in images.items():
            bundle.write(png, f"{style}/Lefty-Taxi.png")
        bundle.writestr("Read me.txt", instructions)
