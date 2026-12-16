# The Box Shelf

Open `index.html` to explore the Weekend Edition, Special Features and Works in Progress. To start with a particular game, append its slug, as in `index.html?box=stationary`.

Drag with a mouse or swipe sideways on a phone. The Front and Back buttons show the printed panels straight on. Focus the box and use the arrow keys to turn or tilt it. Home restores the opening angle. “Read the box back” opens the printed description and game facts as text.

## On The Color Pages

The front page uses its own periodicals shelf in section C3. The standalone viewer shares the same box art. To embed it on another page, include this element and load the script once. The optional `line` attribute selects one group, as on the Special Features page.

```html
<color-pages-shelf id="box-shelf">
  <a href="./web-spin/index.html">Explore the game boxes</a>
</color-pages-shelf>
<script defer src="./web-spin/box-shelf.js"></script>
```

## How it works

Six WebP images form a CSS 3D box. Column Inches and Out of Sequence use the Game Boy Color print proportions of 96 × 122 × 20 mm. The Compositor and Stationary use the landscape Playdate proof proportions of 200 × 110 × 24 mm. The Playdate games are digital editions with no cartridge.

The component resolves image and stylesheet paths relative to its script. It picks up the publication’s typefaces and colors from the page. It waits until the shelf approaches the viewport to load the first set of faces, then fetches another set when a different game is selected. If textures fail, the still render remains available. The standalone page includes all posters for JavaScript-disabled browsers. Reduced-motion preferences disable animated transitions.

## Updating a proof

Copy the six WebP panels from the print proof's `faces/` folder into `web-spin/assets/<slug>/`. Export the box render as `poster.webp` at 540 pixels wide for Game Boy Color or 960 for Playdate. Make 96-pixel-wide copies of the front and back as `front.96.webp` and `back.96.webp` for the periodicals shelf. From the site root, run `python3 tools/box_gloss.py` with NumPy and Pillow installed, then `python3 build.py`. Keep the printed text in `box-shelf.js` and the fallback gallery in `index.html` in sync with the proof.
