"""Make local classic-script payloads so double-clicking index.html works offline."""
import base64
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main():
    sys.path.insert(0, str(ROOT / "production"))
    from editions import EDITION_SLUGS, catalog
    (HERE / "catalog.js").write_text("window.cartridgeCatalog = " +
                                     json.dumps(catalog(), ensure_ascii=False, indent=2) + ";\n")
    output = HERE / "models"
    output.mkdir(exist_ok=True)
    for slug in sys.argv[1:] or EDITION_SLUGS:
        if slug not in EDITION_SLUGS:
            raise ValueError(f"Unknown game: {slug}")
        data = (ROOT / "models" / f"{slug}.glb").read_bytes()
        if data[:4] != b"glTF":
            raise ValueError(f"Invalid GLB: {slug}")
        payload = base64.b64encode(data).decode("ascii")
        (output / f"{slug}.js").write_text(f'window.receiveCartridge("{slug}","{payload}");\n')


if __name__ == "__main__":
    main()
