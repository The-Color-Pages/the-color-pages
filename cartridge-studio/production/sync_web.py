"""Build the website cartridge catalog and its lightweight still images."""
import json
import shutil
from pathlib import Path

from PIL import Image

from editions import EDITION_SLUGS, PRODUCTION, catalog, edition


BLUE_RX = Path("artwork/lefty-taxi/rx-oval-light/cartridge")
BLUE_SLUG = "lefty-taxi-blue-rx"


def website_catalog():
    entries = catalog()
    lefty = next(game for game in entries if game["slug"] == "lefty-taxi")
    original = {**lefty, "slug": "lefty-taxi-red", "assetSlug": "lefty-taxi", "edition": "Original red"}
    lefty.update({
        "slug": BLUE_SLUG, "edition": "Blue RX", "box": "lefty-taxi",
        "shell": "#AED8FC", "finish": "Clear sky blue", "opaqueFinish": "Cobalt lacquer",
        "build": "Dec 5 pre-release · b2680ba4", "romKiB": 256,
        "modelUrl": "../" + (BLUE_RX / "lefty-taxi.glb").as_posix(), "alternate": original,
    })
    return entries


def sync():
    studio = PRODUCTION.parent
    target = studio.parent / "cartridges"
    source_art = studio.parent / BLUE_RX
    files = [(studio / "mapper-reference/mapper-guide.pdf", target / "mapper-guide.pdf")]
    for slug in EDITION_SLUGS:
        files.append((studio / "models" / f"{slug}.glb", target / "models" / f"{slug}.glb"))
        folders = ("", "opaque", "boards") if edition(slug)["hardware"] else ("",)
        for folder in folders:
            files.append((studio / "web" / folder / f"{slug}.webp",
                          target / "posters" / folder / f"{slug}.webp"))
    posters = [(source_art / f"lefty-taxi-{style}.png", target / "posters" / folder / f"{BLUE_SLUG}.webp")
               for style, folder in (("clear", ""), ("opaque", "opaque"), ("board", "boards"))]
    for source in [source_art / "lefty-taxi.glb", *(src for src, _ in files + posters)]:
        if not source.is_file():
            raise FileNotFoundError(source)
    for source, destination in files:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    for source, destination in posters:
        with Image.open(source) as image:
            image.thumbnail((960, 1220), Image.Resampling.LANCZOS)
            image.save(destination, "WEBP", quality=94, method=6, exact=True)
    (target / "catalog.js").write_text(
        "window.cartridgeCatalog = " + json.dumps(website_catalog(), ensure_ascii=False, indent=2) + ";\n"
    )


if __name__ == "__main__":
    sync()
