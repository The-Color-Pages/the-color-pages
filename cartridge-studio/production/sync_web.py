"""Copy finished cartridge artwork and the mapper guide into the local website."""
import shutil
from pathlib import Path

from editions import EDITION_SLUGS, PRODUCTION, edition


def sync():
    studio = PRODUCTION.parent
    target = studio.parent / "cartridges"
    files = [(studio / "viewer/catalog.js", target / "catalog.js"),
             (studio / "mapper-reference/mapper-guide.pdf", target / "mapper-guide.pdf")]
    for slug in EDITION_SLUGS:
        files.append((studio / "models" / f"{slug}.glb", target / "models" / f"{slug}.glb"))
        folders = ("", "opaque", "boards") if edition(slug)["hardware"] else ("",)
        for folder in folders:
            files.append((studio / "web" / folder / f"{slug}.webp",
                          target / "posters" / folder / f"{slug}.webp"))
    for source, _ in files:
        if not source.is_file():
            raise FileNotFoundError(source)
    for source, destination in files:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)


if __name__ == "__main__":
    sync()
