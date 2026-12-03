# The Box Shelf

Open `index.html` to try the four boxes. Drag with a mouse or swipe sideways on a phone. The Front and Back buttons show the printed panels straight on. Focus the box and use the arrow keys to turn or tilt it. Home restores the opening angle. “Read the box back” opens the printed description and game facts as text.

## On The Color Pages

The site's `index.html` places the shelf just before Play on Hardware and links to it from the section nav as Box Shelf. To place it somewhere else, move this element and keep the script loaded once on the page.

```html
<color-pages-shelf id="box-shelf">
  <a href="./web-spin/index.html">Explore the game boxes</a>
</color-pages-shelf>
<script defer src="./web-spin/box-shelf.js"></script>
```

## How it works

Six WebP images form a CSS 3D box in the original 96 × 122 × 20 proportions. The pointer controls horizontal rotation and vertical tilt. Front and Back snap to the corresponding face. The shadow and background stay fixed while the artwork turns.

The component resolves image and stylesheet paths relative to its script, including under the site's `/the-color-pages/` project path. It picks up the publication’s typefaces and colors from the page. It waits until the shelf approaches the viewport to load the first set of faces, then fetches another set when a different game is selected. If textures fail, the still render remains available. The standalone page includes all four posters for JavaScript-disabled browsers. Reduced-motion preferences disable animated transitions.

The installation uses static HTML, CSS, JavaScript and local images. The box artwork and screenshots are from The Color Pages print set.
