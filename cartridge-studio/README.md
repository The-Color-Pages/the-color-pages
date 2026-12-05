# The Color Pages cartridge studio

Open `viewer/index.html` to turn any of the six cartridges and inspect its front, back and connector. The desktop viewer works from the extracted folder. Its fonts, renderer and models are bundled locally.

For a page on The Color Pages website, use a transparent WebP directly or embed the viewer with a game selected. Both examples assume the `cartridge-studio` folder sits beside the page.

```html
<img src="cartridge-studio/web/honey-tilt.webp" alt="Honey Tilt in a clear amber cartridge"
     width="960" height="1093" loading="lazy" style="max-width:100%;height:auto">

<iframe src="cartridge-studio/viewer/index.html#lefty-taxi" title="Rotate the Lefty Taxi cartridge"
        width="800" height="680" loading="lazy" style="max-width:100%;border:0"></iframe>
```

| Asset | Where to find it |
| --- | --- |
| Six-cartridge gallery | `collection-preview.jpg` |
| Clear, opaque and exposed-board comparison | `hardware-collection.jpg` |
| Illustrated mapper reference and individual board renders | `mapper-reference/mapper-guide.pdf` and `mapper-reference/` |
| Verified ROM headers, revisions, checksums and source locations | `production/game-hardware.json` |
| Two-page visual and print guide | `cartridge-brand-guide.pdf` |
| Individual front and rear studio renders at 1440 × 1640 | `renders/{game}-front.png` and `renders/{game}-back.png` |
| 960 px wide front views with transparent backgrounds for the website | `web/{game}.webp`, `web/opaque/{game}.webp` and `web/boards/{game}.webp` |
| Individual textured 3D objects in metres | `models/{game}.glb` |
| Editable shells, shader nodes and packed artwork in Blender 4.5 | `models/the-color-pages-cartridges.blend` |
| Individual label artwork | `labels/{game}.pdf` for print and `labels/{game}.png` for texture mapping |
| Six labels on a US Letter sheet at actual size | `labels/six-label-proof.pdf` |

## Shells and labels

The newspaper masthead runs vertically along the cream edge of each label. That leaves the illustrated scene clear and the game title horizontal. The molded crown carries the publisher name, with a printer’s registration mark for Weekend Edition or an eight-point star for Special Features. The reverse carries the edition name.

| Game | Default clear plastic | Opaque finish | Build mapper | ROM |
| --- | --- | --- | --- | --- |
| Inkspring | Blackberry glass | Blackberry ink | MBC3 · RTC | 256 KiB |
| Prism Sudoku | Frosted glacier | Glacier enamel | MBC5 · rumble | 256 KiB |
| Honey Tilt | Clear honey | Honey enamel | MBC3 · RTC | 256 KiB |
| Cypher Grid Zero | Field glass | Field olive | MBC5 · rumble | 512 KiB |
| Lefty Taxi | Cab candy with cream checks | Cab lacquer | MBC5 · rumble | 128 KiB |
| Excitebird | Helmet crystal with twin stripes | Helmet pearl | MBC5 · rumble | 256 KiB |

All seven selected binaries declare 32 KiB of battery-backed RAM. The model follows the ROM header at 0x0147–0x0149. For Honey Tilt, the daily-hives browser build declares MBC3 with a clock. The v1.0.0 download declares MBC5 with rumble. Its model and images use the filename stem `honey-tilt-v1`. The other builds, sources and hashes are listed in [the hardware manifest](production/game-hardware.json). [Pan Docs cartridge header](https://gbdev.io/pandocs/The_Cartridge_Header.html#0147--cartridge-type)

Choose **Clear**, **Opaque** or **Board only** in the viewer. Under Honey Tilt, **Game build** switches between the daily-hives browser board and the v1.0.0 download. A future game with unspecified hardware uses only an opaque shell. The controller family, memory capacity and feature flags come from the selected binaries. Chip placement, board routing, save cells and compact vibration motors are illustrative assemblies for these homebrew shells. A ROM header cannot identify a particular manufactured board.

The modeled shell is approximately 57 × 65 × 8.3 mm. It includes a recessed front label, thumb flutes, a recessed screw, a representative PCB and an open lower edge. Shape references include an original Color cartridge and an independent cartridge-holder drawing. [Original shell and PCB](https://gbhwdb.gekkio.fi/cartridges/CGB-AZ7E-0/silvis-1.html) · [Cartridge-holder dimensions](https://github.com/Sanqui/cartholder/blob/master/cartholder-gameboy.scad)

## Print a fit proof

Print `labels/six-label-proof.pdf` at **100% / Actual Size**. Its scale bar should measure 50 mm. Cut one paper sample and check it against the intended shell before ordering stickers. The design uses a 42 × 36 mm trim with 2 mm corner radii and a 1.5 mm type inset. Each individual PDF has a rectangular TrimBox and 2 mm bleed. Give the corner radius to the cutter separately. Physical fit has not been tested.

## Rebuild the assets

The GLBs embed the printed textures. The Blender collection preserves the native material effects, including the fine grain and pearlescent finish. For stills that match the guide, use the supplied PNGs. Lighting and support for material extensions vary across 3D viewers.

Run the following commands from this folder. `production/render.py` requires Blender 4.5 with Cycles. It also accepts `--game lefty-taxi` to rebuild one cartridge, and `--cpu` for software rendering.

```sh
blender --background --python production/render.py -- --editable
python3 viewer/embed_models.py
```

The web cutouts use the same front camera and a transparent film. To rebuild them in an environment with Blender's `bpy` 4.5 module and Pillow, run `python3 production/web_cutouts.py`.

The original box illustrations and house fonts live in the earlier box-art packs. To rebuild label layouts or the guide, install Pillow, ReportLab and Poppler, then point these scripts at the directory containing both `the-color-pages-box-art` and `the-color-pages-special-features`.

```sh
python3 production/build_labels.py --source-root /path/to/box-packs
python3 production/brand_book.py --source-root /path/to/box-packs
python3 production/hardware_sheet.py --fonts /path/to/box-packs/the-color-pages-box-art/production/fonts
```

The [mapper atlas instructions](mapper-reference/README.md#rebuild) cover the separate boards and field guide. When rebuilding inside the website checkout, run `python3 production/sync_web.py` after the cutouts, models and mapper guide are ready. Run `python3 build.py` from the website root to refresh the shelf thumbnail revisions.
