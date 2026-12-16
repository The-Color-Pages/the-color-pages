# Cartridge viewer

Open **index.html** in a WebGL 2 browser. The six cartridges, labels, typeface and lighting all load locally. Keep the viewer folder beside the models and web folders when unpacking the collection.

Choose a title, drag the cartridge to rotate, then scroll or pinch to zoom. Front and Back return to preset angles. With the canvas focused, the arrow keys rotate, + and − zoom, and Home and End select the front and rear views. Clear, Opaque and Board only switch the shell finish or expose the hardware. Honey Tilt’s Game build selector swaps between v1.1.0 (browser and download) and the original v1.0.0 cartridge. A browser without WebGL displays the matching still for each selection.

## Rebuilding

From disk, the page loads one local script from `viewer/models/` for the selected cartridge. Each script contains the original GLB bytes. Over HTTP, the page reads the same texture-embedded files directly from `../models/`. To refresh the offline model copies and the catalog after exporting new cartridges, run `python3 viewer/embed_models.py` from the cartridge-studio directory. Append one or more game slugs to regenerate a subset.

Three.js 0.180.0, its GLTFLoader and OrbitControls, and its procedural RoomEnvironment are bundled in `runtime/three-viewer.min.js`. The Three.js MIT and UnifrakturCook SIL Open Font licenses are in `runtime/`. To rebuild the runtime in a temporary directory, copy `runtime-entry.js` there, run `npm install three@0.180.0`, then run `bun build runtime-entry.js --target=browser --format=iife --minify --outfile=three-viewer.min.js`. Copy the output into `viewer/runtime/`.
