# The Color Pages

The weekend games section, in full color. A one-page site for free Game Boy Color games: three to play now and three more on the way.

**[Read The Color Pages](https://gastevens.github.io/the-color-pages/)**

| Game | Status | Version | Play | Source |
| --- | --- | --- | --- | --- |
| Prism Sudoku | Released | 3.1 | [In your browser](https://gastevens.github.io/your-prism-sudoku/) | [your-prism-sudoku](https://github.com/gastevens/your-prism-sudoku) |
| Inkspring | Released | 1.10.0 | [In your browser](https://gastevens.github.io/your-inkspring/) | [your-inkspring](https://github.com/gastevens/your-inkspring) |
| Honey Tilt | Beta | 1.0.0 | [In your browser](https://gastevens.github.io/your-honey-tilt/) | [your-honey-tilt](https://github.com/gastevens/your-honey-tilt) |
| Cypher Grid Zero | Pre-release | In development | Not yet | Not public yet |
| Excitebird | Pre-release | In development | Not yet | Not public yet |
| Lefty Taxi | Pre-release | In development | Not yet | Not public yet |

The site is plain HTML, CSS and a few lines of JavaScript.

## Editing a game listing

Every game's story, card, byline, download buttons, Box Score table and hardware links come from [`data/games.json`](data/games.json). The page layout lives in [`src/index.template.html`](src/index.template.html). After editing either one, rebuild the page:

```sh
python3 build.py
```

Commit the regenerated `index.html` with your change. A pull request check runs `python3 build.py --check` and fails if `index.html` is out of date. Each game's `status` is `released`, `beta` or `pre-release`. It sets the badge in the byline, the card's button and the Status row of the Box Score. Released and beta games get Play and download buttons; a pre-release game gets dashed "coming" buttons. Download buttons point to each repository's latest release. A game with `"has_releases": false` and a `main_assets` path links to the file on `main` until its first release. A missing file shows a dashed "coming" button. The Weekend Feature at page B1 is the `feature` block; point its `game` at another slug to rotate it.

To preview the site, serve this folder:

```sh
python3 -m http.server 4173
```

## The Box Shelf

`web-spin/` holds the Box Shelf, a small web component that lets visitors turn each game's box in 3D. It loads its own stylesheet and WebP faces relative to `box-shelf.js`, picks up the page's fonts and colors, and falls back to a link to `web-spin/index.html` (still images) when it can't run. To add a box, drop six faces and a poster into `web-spin/assets/<slug>/` and add the game to the list at the top of `box-shelf.js`.

`special-features/` is a second shelf for the Special Features line (Excitebird and Lefty Taxi), with its own element, `<color-pages-special-shelf>`. Games in that line have `"line": "special"` in `games.json`, which prints the line's black star banner over their stories. Its source files, print wraps and build scripts are in the Special Features box set, not in this repository.

The box artwork, renders and the social preview image in `assets/boxes/` come from The Color Pages print set. The fourth game is **Cypher Grid Zero**. Its title screen still reads Cipher until the game is rebuilt.

Screenshots in `assets/` come from the game repositories and keep their licenses. The Color Pages isn't affiliated with any newspaper, or with Nintendo, ModRetro or Analogue.
