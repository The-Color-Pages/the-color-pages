# Cartridge board atlas

Fifteen component-side illustrations for The Color Pages. The gold connector is at the lower edge of each board. The individual PNGs have transparent backgrounds. Each GLB is a rotatable, metre-scaled assembly with its PCB and IC artwork embedded. Open it in Blender or a glTF viewer. The component side faces +Z and the connector points down.

[Visual index](mapper-atlas.jpg) · [Illustrated field guide with source links](mapper-guide.pdf)

| Board render | 3D model | Hardware shown | Sources |
| --- | --- | --- | --- |
| [MBC1](renders/mbc1.png) | [GLB](models/mbc1.glb) | Up to 2 MiB ROM or 32 KiB banked RAM | [Pan Docs](https://gbdev.io/pandocs/MBC1.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-MQE-0/3615retro-1.html) |
| [MBC2](renders/mbc2.png) | [GLB](models/mbc2.glb) | 256 KiB ROM  /  512 × 4-bit RAM | [Pan Docs](https://gbdev.io/pandocs/MBC2.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-AYJ-0/gekkio-1.html) |
| [MBC3](renders/mbc3.png) | [GLB](models/mbc3.glb) | 2 MiB ROM  /  32 KiB RAM  /  RTC | [Pan Docs](https://gbdev.io/pandocs/MBC3.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/CGB-BYTE-0/comrade-claire-1.html) |
| [MBC5](renders/mbc5.png) | [GLB](models/mbc5.glb) | 8 MiB ROM  /  512 addressable banks | [Pan Docs](https://gbdev.io/pandocs/MBC5.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/CGB-BVPP-0/ikk5-1.html) |
| [MBC6](renders/mbc6.png) | [GLB](models/mbc6.glb) | 1 MiB writable flash  /  two 8 KiB windows | [Pan Docs](https://gbdev.io/pandocs/MBC6.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/CGB-BMVJ-0/gekkio-1.html) |
| [MBC7](renders/mbc7.png) | [GLB](models/mbc7.glb) | Two-axis tilt  /  256 B serial EEPROM | [Pan Docs](https://gbdev.io/pandocs/MBC7.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/CGB-KTNE-0/endrift-1.html) |
| [MMM01](renders/mmm01.png) | [GLB](models/mmm01.glb) | Menu in the final 32 KiB of ROM | [Pan Docs](https://gbdev.io/pandocs/MMM01.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-AM3J-0/gekkio-1.html) |
| [M161](renders/m161.png) | [GLB](models/m161.glb) | Eight 32 KiB banks  /  one selection | [Pan Docs](https://gbdev.io/pandocs/M161.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-MMTRA-0/3615retro-1.html) |
| [MBC1M](renders/mbc1m.png) | [GLB](models/mbc1m.glb) | Up to four 256 KiB game regions | [Pan Docs](https://gbdev.io/pandocs/MBC1.html#mbc1m-1-mib-multi-game-compilation-carts) |
| [HuC1](renders/huc1.png) | [GLB](models/huc1.glb) | ROM and RAM banks  /  infrared link | [Pan Docs](https://gbdev.io/pandocs/HuC1.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-AM6J-0/gekkio-1.html) |
| [HuC-3](renders/huc3.png) | [GLB](models/huc3.glb) | Battery-backed RTC  /  speaker  /  infrared | [Pan Docs](https://gbdev.io/pandocs/HuC3.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-HFAJ-0/gekkio-1.html) |
| [TAMA5](renders/tama5.png) | [GLB](models/tama5.glb) | TAMA5 mapper  /  TAMA6 MCU  /  RTC | [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-AOMJ-0/3615retro-1.html) |
| [EMS](renders/ems.png) | [GLB](models/ems.glb) | GB USB Smart Card 64M  /  8 MiB flash | [Pan Docs](https://gbdev.io/pandocs/othermbc.html#ems) · [Programmer documentation](https://github.com/mikeryan/ems-flasher) |
| [Wisdom Tree](renders/wisdom-tree.png) | [GLB](models/wisdom-tree.glb) | 74LS377 latch  /  32 KiB ROM windows | [Pan Docs](https://gbdev.io/pandocs/othermbc.html#wisdom-tree) |
| [ROM only](renders/rom-only.png) | [GLB](models/rom-only.glb) | 32 KiB direct ROM  /  no bank switching | [Pan Docs](https://gbdev.io/pandocs/nombc.html) · [Board photographs](https://gbhwdb.gekkio.fi/cartridges/DMG-AWA-0/beckybecky125-1.html) |

The two additional reverse views show the [HuC-3 sounder](renders/huc3-rear.png) and [TAMA5 backup cell](renders/tama5-rear.png). Their mounting positions are illustrative. The photographed bare board backs expose the traces.

## Reading the hardware

The plates use a common view and approximate cartridge footprint to make the assemblies easy to compare. The board shape, component placement, traces, package markings and solder mask are illustrative. The linked photographs and controller documentation identify commercial parts and capabilities.

- MBC1M uses a standard MBC1 with different board wiring. The M161 selects games through a 74HC161 counter. Wisdom Tree uses a 74LS377 latch.
- MBC3 is illustrated with its clock hardware. Individual MBC3 cartridge types can omit the timer circuitry.
- EMS is represented by the GB USB Smart Card 64M product family. Its exact board revision, controller silicon and routing remain unspecified. Pan Docs records unresolved questions about register behavior.
- The 256-byte MBC7 save memory and two-axis sensor shown are separate devices on the Kirby Tilt ’n’ Tumble board.
- ROM only is an explicitly specified, directly mapped cartridge type. A missing game-build specification supplies no evidence for that type.

## Rebuild

From the mapper-reference directory, run the first command with Python and the Blender 4.5 `bpy` module, plus Pillow. It imports the shared board builder from `../production/mapper_boards.py`. The second command needs Pillow, ReportLab, and the house typefaces included with the original Color Pages box art.

```sh
python3 production/render_boards.py
python3 production/render_boards.py --models-only
python3 production/compose.py --fonts /path/to/the-color-pages-box-art/production/fonts
```

Pass `--boards mbc5 mbc7` for selected renders, or `--draft --output /path/to/proofs` for small camera proofs.
