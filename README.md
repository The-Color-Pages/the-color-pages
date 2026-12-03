# The Color Pages

The weekend games section, in full color. A one-page site for free Game Boy Color puzzle games: three to play now and a fourth on the way.

**[Read The Color Pages](https://gastevens.github.io/the-color-pages/)**

| Game | Version | Play | Source |
| --- | --- | --- | --- |
| Prism Sudoku | Current v3 build (newer than v3.0.1) | [In your browser](https://gastevens.github.io/your-prism-sudoku/) | [your-prism-sudoku](https://github.com/gastevens/your-prism-sudoku) |
| Inkspring | 1.10.0 | [In your browser](https://gastevens.github.io/your-inkspring/) | [your-inkspring](https://github.com/gastevens/your-inkspring) |
| Honey Tilt | First release | [In your browser](https://gastevens.github.io/your-honey-tilt/) | [your-honey-tilt](https://github.com/gastevens/your-honey-tilt) |
| Cypher Grid Zero | Coming soon | Not yet | Not public yet |

The site is plain HTML, CSS and a few lines of JavaScript. To preview it, serve this folder:

```sh
python3 -m http.server 4173
```

## The Box Shelf

`web-spin/` holds the Box Shelf, a small web component that lets visitors turn each game's box in 3D. It loads its own stylesheet and WebP faces relative to `box-shelf.js`, picks up the page's fonts and colors, and falls back to a link to `web-spin/index.html` (still images) when it can't run. To add a box, drop six faces and a poster into `web-spin/assets/<slug>/` and add the game to the list at the top of `box-shelf.js`.

The box artwork, renders and the social preview image in `assets/boxes/` come from The Color Pages print set. The packaging spells the fourth game **Cypher Grid Zero**; its source project uses **Cipher Grid Zero**.

Screenshots in `assets/` come from the game repositories and keep their licenses. The Color Pages isn't affiliated with any newspaper, or with Nintendo, ModRetro or Analogue.
