# The Color Pages

The weekend games section, in full color. Three releases, three public previews, five games in development and illustrated Weekend Features on games for Game Boy Color and Playdate.

**[Read The Color Pages](https://the-color-pages.github.io/the-color-pages/)**

| Game | Status | Version | Play | Public project |
| --- | --- | --- | --- | --- |
| Prism Sudoku | Released | 3.4 | [In your browser](https://the-color-pages.github.io/your-prism-sudoku/) | [your-prism-sudoku](https://github.com/The-Color-Pages/your-prism-sudoku) |
| Inkspring | Released | 1.12.0 | [In your browser](https://the-color-pages.github.io/your-inkspring/) | [your-inkspring](https://github.com/The-Color-Pages/your-inkspring) |
| Honey Tilt | Released | 1.1.0 | [In your browser](https://the-color-pages.github.io/your-honey-tilt/) | [your-honey-tilt](https://github.com/The-Color-Pages/your-honey-tilt) |
| Cypher Grid Zero | Pre-release | 0.9.0 beta 1 | [Download the HTML player](https://github.com/The-Color-Pages/your-cypher-grid-zero/releases/tag/v0.9.0-beta.1) | [your-cypher-grid-zero](https://github.com/The-Color-Pages/your-cypher-grid-zero) |
| Excitebird | Pre-release | In development | Not yet | Not public yet |
| Lefty Taxi | Pre-release | 1.0.0 beta 3.1 | [Play the beta](https://the-color-pages.github.io/your-lefty-taxi/) | [your-lefty-taxi](https://github.com/The-Color-Pages/your-lefty-taxi) |
| Air & Fir | Pre-release | 0.1.0 alpha | [Download the cartridge](https://github.com/The-Color-Pages/your-air-and-fir/releases/tag/v0.1.0-alpha) | [your-air-and-fir](https://github.com/The-Color-Pages/your-air-and-fir) |

The Works in Progress section follows [Column Inches](features/column-inches/) and [Out of Sequence](features/out-of-sequence/) for Game Boy Color, and [The Compositor](features/compositor/) and [Stationary](features/one-more-pencil/) for Playdate. These are development stories, with no public builds linked.

## How the paper is laid out

| Page | Path | Made from |
| --- | --- | --- |
| Front page | `index.html` | `src/index.template.html` and `data/games.json` |
| A1–A7, one page per catalog game | `games/<slug>/` | the game's entry in `data/games.json`, plus `data/releases/<slug>.json` |
| The Manuals, section front | `manuals/` | every game's manual |
| M1–M7, one manual per game | `manuals/<slug>/` | `data/manuals/<slug>.html` or its illustrated print manuscript |
| Weekend Features, B1 | `features/` and `features/<slug>/` | `feature.stories` in `data/games.json` and the articles in `data/features/` |
| Special Features, S1 | `special-features/` | `special_features` in `data/games.json`, plus the box shelf |
| Play on Hardware, D1 | `play-on-hardware/` | `src/hardware.template.html` (steps, official how-to links, emulator listings) and each game's downloads (the Downloads table) |
| Box Scores, C2 | `box-scores/` | every game's Box Score, with links to turn its 3D box and cartridge, emulator artwork and the manual; play, downloads, release notes and GitHub stay on the game page |
| Minis, N | `minis/` and `minis/<slug>/` | `minis` in `data/games.json`, `src/mini.template.html` and the shared player in `minis/player/` |

### Front page

**Today’s Games** lists only games with `status` set to `released` in `data/games.json`. **Around Town** lists every other game. Open betas keep their play and bug report links there. A published build can make the news while the game is still in testing.

The news covers the three games with the most recent published updates, including alphas and betas. Each game gets at most one story. Ties follow the game order in `data/games.json`. Each story prints the opening of the release notes and up to three items, then links to the full changelog on the game's page.

**The Weekend Feature** and the Minis appear between stories two and three. B1 rotates randomly on page load. Set `pin_until` on a story in `feature.stories` to hold it until the start of that date in the reader’s local time. For example, `"pin_until": "2027-01-15"` keeps *Home for the Holidays* in place through January 14. The Inside entry follows the displayed story. Without JavaScript the newest feature appears.

The periodicals shelf follows the catalog in game order. Works in Progress follow at the right, grouped by platform. Release dates and news placement do not reorder it.

`nav()` in `build.py` builds the section bar. Games and Weekend Features open as menus. On the front page, readers can find manuals through Inside, Box Scores and the Box Shelf. Interior pages also include Manuals in the section bar.

## Manuals and release notes

Synced manuals use the gameplay part of the game's public README: everything from the `manual.from` heading up to, not including, the `manual.to` heading (usually "Get it running"), so build, install and flashing steps stay out. Pull fresh copies of every manual and every release's notes with:

```sh
pip install markdown-it-py==3.0.0
python3 tools/sync_games.py
python3 build.py
```

The sync writes `data/manuals/` and `data/releases/`. For a synced manual, give the game a public `repo` and a `manual` block with its README headings. For a manual written for the site, edit `data/manuals/<slug>.html` directly and omit the `manual` block. Use `<h2 id="…">` for each contents entry. When no separate HTML guide exists, the online reader uses the chapters, screenshots and reference card from `data/print-manuals/<slug>.json`. The shelf, game page and Manuals index link to the online reader. A game with neither source shows “Manual coming.”

Each `manual_pdf` entry in `data/games.json` points to the finished print edition under `assets/<slug>/manual/`. Readers can download it directly from the shelf, the Manuals index and the individual guide.

To rebuild the six illustrated booklets from their JSON manuscripts, install ReportLab and Pillow, then run:

```sh
python3 tools/build_print_manuals.py --fonts /path/to/production/fonts
python3 build.py
```

The font folder is the production font kit used for the Air & Fir booklet. The normal website build serves the checked-in PDFs and uses only the Python standard library.

## Editing a game listing

Every game's story, card, byline, download buttons, Box Score table and hardware links come from [`data/games.json`](data/games.json). The page layout lives in [`src/index.template.html`](src/index.template.html). After editing either one, rebuild the paper:

```sh
python3 build.py
```

Commit the regenerated pages with your change. A pull request check runs `python3 build.py --check` and fails if any generated page is out of date. Each game's `status` is `released`, `beta`, `pre-release` or `coming-soon`. It sets the front-page listing, the badge in the byline and the Status row of the Box Score.

The download links use the files listed in the latest public release, including tagged previews for games in pre-release. The site prefers versioned ROMs and offers a standalone browser download when the release includes a `-play.html` file. A missing file shows a dashed “coming” button. Keep `development_note` in a game listing separate from the changelog to distinguish work in progress from changes in the public build.

The front page’s Accessibility section uses `feature.sidebar` for a catalog-wide note on grayscale and the three color-blind modes, followed by a link to the paper’s black-and-white edition switch.

Each game page leads with the cover art and puts the box art at the top of the sidebar, captioned "<Game> cover art" and "<Game> box art". Both link to full-size PNGs for emulator front ends: `assets/<slug>/cover-art.png` (the box illustration) and `assets/<slug>/box-art.png` (the box front, from the Box Shelf renders). Replace those files when the art changes.

To preview the site, serve this folder:

```sh
python3 -m http.server 4173
```

## Weekend Features

Unless a story is pinned, B1 rotates through `feature.stories` on each visit and shows the latest dated story without JavaScript. Each story’s `lede` controls how many opening paragraphs appear on the front page (one by default).

For a game without a cartridge listing, replace the story’s `game` field with `"pitch": { "label": "Stationary", "platform": "Playdate", "ink": "g" }`. Give each new project one such entry. It appears on the front page under Works in Progress and in both menus. The footer counts each of these titles alongside the games already in the catalog. Once a game has its own listing, use its `game` slug instead. Story-specific `article.css` and `article.js` files in `assets/features/<slug>/` are included only on that feature’s page.

Use an original illustration from the article for `hero`. Store it in `assets/features/<slug>/` and include it in `data/features/<slug>.html` with `src="{root}assets/features/<slug>/…"`. Gameplay captures can illustrate the rules inside the story. The standard front-page excerpt, archive and link preview all use the same key art. A seasonal `poster_headline` uses the article’s full-page advertisement on B1. Run `python3 tools/make_thumbs.py` after changing artwork, then rebuild with `python3 build.py`.

## Minis

The Minis section plays five minigames pulled out of Prism Sudoku: Minesweeper, Block Run, Prism Ski, Free Cell and Mahjong. They are played on the site only. No page links their ROMs, and they stay out of the Downloads table and Play on Hardware.

The website games use full boards and continuous runs. Minesweeper requires the 67 safe squares beyond the opening four. Free Cell requires all 32 cards and Mahjong all 18 pairs. Those three track consecutive boards cleared. Block Run tracks lines until top-out and Prism Ski tracks meters until a crash. The v2 save keys keep these records separate from the earlier short rounds.

Each mini has a page at `minis/<slug>/` with the browser player and a `gbstudio.json` that `build.py` writes, and a checked-in ROM, `minis/<slug>/game.gbc`. The ROMs are built in the private prism-sudoku repository with `tools/build_minis.py`; copy each one in as `game.gbc`, refresh `assets/minis/<slug>.png` from the corresponding `<slug>-play.png` playtest frame, then run `python3 build.py` and `python3 build.py --check`. The player in `minis/player/` is the GB Studio web player (binjgb, MIT, see `minis/player/LICENSE.txt`), changed so every mini keeps its own browser save. The stills in `assets/minis/` are screenshots of each mini's first round. The front page's Minis column, beside the Weekend Feature, uses the tile icons in `assets/minis/icons/` (`<slug>.png` is the 256px original, `<slug>-192.webp` the copy the page loads).

## The Box Shelf

`#shelf` on the homepage lets readers turn each box and switch to its cartridge when there is one. A catalog box links to its game and available manuals. A work in progress links to its Weekend Feature and full-size box art. Each feature and the Box Scores gallery link back to the matching spine through `?box=<slug>#shelf`.

The previous and next buttons loop through the boxes or cartridges in shelf order. Cartridge browsing skips titles without a cartridge. The left and right arrow keys browse when either button has focus and rotate the item when its spine or canvas has focus.

For games in development, set `feature.stories[].pitch.box_slug` in `data/games.json` to the folder name under `web-spin/assets/`. The article slug can differ, as it does for Stationary. Put the downloadable front at `assets/<slug>/box-art.png`. Playdate boxes use the landscape 200 × 110 × 24 mm format and have no cartridge. The Game Boy Color format is 96 × 122 × 20 mm.

`cartridges/` contains the interactive viewer, build-specific GLB models and their WebP previews. The viewer’s return link reopens the same box. Cartridge files use the game slug unless `cartridge_slug` in `data/games.json` specifies another name. The two new Game Boy Color cartridges also have 36 views in `cartridges/posters/opaque/<slug>/` for dragging on the shelf without WebGL.

The cartridge viewer offers clear plastic, opaque plastic and the exposed board for released games with a verified mapper. Beta and unreleased games, and any build without a mapper, show only the opaque shell, on the homepage shelf too. `build.py` writes each game's `status` from `data/games.json` to `cartridges/status.js`, so a game turns clear when its status becomes `released`. Honey Tilt’s [v1.1.0 download](https://github.com/The-Color-Pages/your-honey-tilt/releases/tag/v1.1.0) and [browser edition](https://the-color-pages.github.io/your-honey-tilt/) both use the same MBC3 build. The viewer keeps the v1.0.0 MBC5 cartridge for comparison. The viewer reads its build metadata from `cartridges/catalog.js`. The [illustrated mapper guide](cartridges/mapper-guide.pdf) covers the reference boards.

The [cartridge studio](cartridge-studio/README.md) contains the editable Blender collection, print labels, full-resolution renders and [mapper atlas](cartridge-studio/mapper-reference/README.md).

`web-spin/` holds the standalone box viewer, a web component that lets visitors turn each game's box in 3D. It loads its own stylesheet and WebP faces relative to `box-shelf.js`, picks up the page's fonts and colors, and falls back to a link to `web-spin/index.html` (still images) when it can't run. To add a box, drop six faces and a poster into `web-spin/assets/<slug>/` and add the game to the list at the top of `box-shelf.js`.

`special-features/` holds the Special Features line's box faces and posters (Excitebird, Lefty Taxi and Air & Fir) and its section page, `special-features/index.html`, which `build.py` generates. The standalone viewer uses `<color-pages-shelf>` to show every box. On the Special Features section page, `line="Special Features"` limits the component to that line. A box from another folder sets `dir` in the list at the top of `web-spin/box-shelf.js`. Games in that line have `"line": "special"` in `games.json`, which prints the line's black star banner over their stories. The original print wraps are in the Special Features box set. The blue RX and Air & Fir artwork lives under `artwork/`.

The box artwork, renders and the social preview image in `assets/boxes/` come from The Color Pages print set. The fourth game is **Cypher Grid Zero**. Its title screen still reads Cipher until the game is rebuilt.

Screenshots in `assets/` come from the game repositories and keep their licenses. The Color Pages isn't affiliated with any newspaper, or with Nintendo, ModRetro or Analogue.
