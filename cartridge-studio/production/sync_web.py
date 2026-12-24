"""Build the website cartridge catalog and its lightweight still images."""
import json
import shutil
from pathlib import Path

from PIL import Image

from editions import EDITION_SLUGS, PRODUCTION, catalog, edition


BLUE_RX = Path("artwork/lefty-taxi/rx-oval-light/cartridge")
BLUE_SLUG = "lefty-taxi-blue-rx"
AIR_AND_FIR = Path("artwork/air-and-fir/cartridge")
# The Weekend Edition proofs ship as finished GLBs and stills in cartridges/.
# They have no audited ROM headers or separate board and clear-shell views.
PROOF_FINISHES = {
    "column-inches": ("#16777D", "Lagoon teal"),
    "out-of-sequence": ("#DA4425", "Poppy red"),
}


def website_catalog():
    entries = catalog()
    lefty = next(game for game in entries if game["slug"] == "lefty-taxi")
    original = {**lefty, "slug": "lefty-taxi-red", "assetSlug": "lefty-taxi", "edition": "Original red"}
    lefty.update({
        "slug": BLUE_SLUG, "edition": "Blue RX", "box": "lefty-taxi",
        "shell": "#AED8FC", "finish": "Clear sky blue", "opaqueFinish": "Cobalt lacquer",
        "build": "v1.0.0-beta.3.1", "romKiB": 256,
        "modelUrl": "../" + (BLUE_RX / "lefty-taxi.glb").as_posix(), "alternate": original,
    })
    entries.append({
        "title": "Air & Fir", "series": "Special Features", "slug": "air-and-fir",
        "shell": "#ADE8C6", "finish": "Fir glass", "opaqueFinish": "Fir enamel",
        "mapper": "MBC5", "romKiB": 512, "ramKiB": 32, "headerType": "0x1E",
        "features": "Rumble · battery-backed RAM", "build": "v0.1.0-alpha",
        "modelUrl": "../" + (AIR_AND_FIR / "air-and-fir.glb").as_posix(),
    })
    games = json.loads((PRODUCTION.parents[1] / "data/games.json").read_text())
    for story in games["feature"]["stories"]:
        pitch = story.get("pitch") or {}
        slug = pitch.get("box_slug")
        if pitch.get("platform") != "Game Boy Color" or slug not in PROOF_FINISHES:
            continue
        shell, finish = PROOF_FINISHES[slug]
        entries.append({
            "title": pitch["label"], "series": "Weekend Edition", "slug": slug,
            "shell": shell, "finish": finish,
            "poster": f"opaque/{slug}.webp", "backPoster": f"opaque/{slug}-back.webp",
        })
    return entries


def sync():
    studio = PRODUCTION.parent
    target = studio.parent / "cartridges"
    files = [(studio / "mapper-reference/mapper-guide.pdf", target / "mapper-guide.pdf")]
    for slug in EDITION_SLUGS:
        files.append((studio / "models" / f"{slug}.glb", target / "models" / f"{slug}.glb"))
        folders = ("", "opaque", "boards") if edition(slug)["hardware"] else ("",)
        for folder in folders:
            files.append((studio / "web" / folder / f"{slug}.webp",
                          target / "posters" / folder / f"{slug}.webp"))
    editions = [(BLUE_RX, "lefty-taxi", BLUE_SLUG), (AIR_AND_FIR, "air-and-fir", "air-and-fir")]
    posters = []
    for directory, name, slug in editions:
        source_art = studio.parent / directory
        if not (source_art / f"{name}.glb").is_file():
            raise FileNotFoundError(source_art / f"{name}.glb")
        for style, folder in (("clear", ""), ("opaque", "opaque"), ("board", "boards")):
            posters.append((source_art / f"{name}-{style}.png", target / "posters" / folder / f"{slug}.webp"))
    for source, _ in files + posters:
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
