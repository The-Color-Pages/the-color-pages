"""Match each shell finish to the hardware declared by that game's audited build."""
import json
from pathlib import Path


PRODUCTION = Path(__file__).resolve().parent
FINISHES = json.loads((PRODUCTION / "finishes.json").read_text())
HONEY_RELEASE = "honey-tilt-v1"
EDITION_SLUGS = (*FINISHES, HONEY_RELEASE)


def label_slug(slug):
    return "honey-tilt" if slug == HONEY_RELEASE else slug


def edition(slug, opaque=False):
    original = FINISHES[label_slug(slug)]
    hardware = json.loads((PRODUCTION / "game-hardware.json").read_text()).get(label_slug(slug))
    if slug == HONEY_RELEASE:
        variant = hardware["evidence"]["other_verified_build"]
        hardware = {**variant, "title": original["title"], "build": variant["build"] + " download"}
    verified = bool(hardware and hardware.get("mapper"))
    clear = verified and not opaque
    solid = {key: value for key, value in original.items() if key != "clear"}
    return {
        **solid, **(original["clear"] if clear else {}),
        "solid": solid, "hardware": hardware if verified else None, "clear_shell": clear,
    }


def catalog():
    def make_entry(slug):
        spec = edition(slug)
        item = {key: spec[key] for key in ("title", "series", "shell", "finish")}
        hardware = spec["hardware"]
        return {
            **item, "slug": slug, "opaqueFinish": spec["solid"]["finish"],
            "mapper": hardware["mapper"].upper() if hardware else None,
            "romKiB": hardware["rom_bytes"] // 1024 if hardware else None,
            "ramKiB": hardware["ram_bytes"] // 1024 if hardware else None,
            "headerType": hardware["header_type"] if hardware else None,
            "features": ({"0x10": "Real-time clock · battery-backed RAM", "0x1E": "Rumble · battery-backed RAM"}
                         .get(hardware["header_type"]) if hardware else None),
            "build": hardware["build"] if hardware else None,
            "hardwareNote": ("The browser player runs a newer build from main, which moved to MBC3 for its clock. "
                             "The v1.0.0 download uses MBC5."
                             if hardware and slug == "honey-tilt" and hardware.get("evidence", {}).get("other_verified_build") else None),
        }
    # The site leads with the build it offers as a download: Honey Tilt's v1.0.0 release (MBC5), with
    # the daily-hives browser build (MBC3) as the alternate. `box` names the shelf box when it differs.
    entries = []
    for slug in FINISHES:
        if slug == "honey-tilt":
            entry = {**make_entry(HONEY_RELEASE), "box": "honey-tilt", "alternate": make_entry(slug)}
        else:
            entry = make_entry(slug)
            if slug == "prism-sudoku":
                entry["box"] = "prism"
        entries.append(entry)
    return entries
