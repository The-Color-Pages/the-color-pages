'use strict';

// The cartridge that trades places with a box on the front page's Box Shelf (C3). script.js loads
// this, and three-viewer.min.js before it, the first time a reader presses "Switch to cartridge".
// It draws one cartridge model at a time into the shelf's canvas, lit by the same lamp as the boxes
// (above and to the left), and the reader turns it by dragging, like the box. A game that isn't
// released yet shows the opaque shell, as on the cartridge page.
window.createShelfCartridge = function (canvas) {
  const T = window.Cartridge3D;
  const options = {antialias: true, alpha: true};
  const context = T && canvas.getContext('webgl2', options);
  if (!context) return null;
  const renderer = new T.WebGLRenderer({canvas, context, ...options});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
  renderer.setClearColor(0, 0);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  // Match viewer.js. Keep the fill low so the printed label holds its color under the lamp.
  renderer.toneMappingExposure = .86;
  renderer.transmissionResolutionScale = .7;
  const scene = new T.Scene();
  const studio = new T.RoomEnvironment();
  const pmrem = new T.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(studio, .035).texture;
  scene.environmentIntensity = .5;
  studio.dispose();
  pmrem.dispose();
  const lamp = new T.DirectionalLight(0xfff5e8, 1.35);
  lamp.position.set(-2.8, 3.3, 4.2);
  scene.add(lamp, new T.HemisphereLight(0xffffff, 0xd7bca8, .4));
  const camera = new T.PerspectiveCamera(34, 1);
  const controls = new T.OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.enableZoom = false;
  const loader = new T.GLTFLoader();
  const cache = new Map();
  let model, ticket = 0;
  const corners = [];
  const view = new T.Vector3();
  const tanHalfFov = Math.tan(camera.fov * Math.PI / 360);

  function draw() {
    if (!model) return;
    // A corner that turns toward the camera can project past the straight-on bounds.
    // Fit all eight corners in camera space, leaving 5% clear on each side.
    camera.updateMatrixWorld();
    let extent = 0;
    for (const corner of corners) {
      view.copy(corner).applyMatrix4(camera.matrixWorldInverse);
      const halfHeight = Math.max(Math.abs(view.x) / camera.aspect, Math.abs(view.y));
      extent = Math.max(extent, halfHeight / -view.z);
    }
    camera.zoom = Math.min(1, .9 * tanHalfFov / extent);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }
  controls.addEventListener('change', draw);

  function fit() {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!(width && height)) return;
    camera.aspect = width / height;
    renderer.setSize(width, height, false);
    draw();
  }

  function face(size) {
    const half = size.multiplyScalar(.5);
    corners.length = 0;
    for (const x of [-half.x, half.x]) {
      for (const y of [-half.y, half.y]) {
        for (const z of [-half.z, half.z]) corners.push(new T.Vector3(x, y, z));
      }
    }
    const distance = half.y * 1.12 / tanHalfFov;
    // The label sits microns above its backing. A tight depth range keeps them distinct.
    const radius = half.length();
    camera.near = distance - radius;
    camera.far = distance + radius;
    controls.target.set(0, 0, 0);
    camera.position.copy(new T.Vector3(.23, .13, 1).normalize().multiplyScalar(distance));
    camera.up.set(0, 1, 0);
    controls.update();
  }

  // The models carry their opaque finish in the material extras (see inspection.js).
  function finish(root, released) {
    root.traverse(node => {
      for (const material of [].concat(node.material || [])) {
        // Bias the printed label toward the viewer at grazing angles, away from the adhesive.
        if (node.userData.cpPart === 'case' && material.map) {
          material.polygonOffset = true;
          material.polygonOffsetFactor = -.25;
          material.polygonOffsetUnits = -1;
        }
        const solid = material.userData;
        if (!solid.opaqueColor) continue;
        if (!solid.clear) {
          solid.clear = {color: material.color.clone()};
          for (const key of ['roughness', 'metalness', 'clearcoat', 'clearcoatRoughness',
                             'transmission', 'opacity', 'transparent']) solid.clear[key] = material[key];
        }
        if (released) {
          material.color.copy(solid.clear.color);
          for (const key of Object.keys(solid.clear)) if (key !== 'color') material[key] = solid.clear[key];
        } else {
          material.color.set(solid.opaqueColor);
          material.roughness = solid.opaqueRoughness;
          material.metalness = solid.opaqueMetallic;
          material.clearcoat = solid.opaqueCoat;
          material.clearcoatRoughness = solid.opaqueCoatRoughness;
          material.transmission = 0;
          material.opacity = 1;
          material.transparent = false;
        }
        material.needsUpdate = true;
      }
    });
  }

  new ResizeObserver(fit).observe(canvas);

  return {
    // Resolves true once the model is drawn, false if another show() or hide() came first.
    async show(url, released) {
      const mine = ++ticket;
      if (!cache.has(url)) {
        cache.set(url, fetch(url).then(r => {
          if (!r.ok) throw new Error('The cartridge model could not be loaded.');
          return r.arrayBuffer();
        }).then(bytes => loader.parseAsync(bytes, '')).catch(error => { cache.delete(url); throw error; }));
      }
      const asset = await cache.get(url);
      if (mine !== ticket) return false;
      if (model) model.removeFromParent();
      model = asset.scene;
      const bounds = new T.Box3().setFromObject(model);
      model.position.sub(bounds.getCenter(new T.Vector3()));
      finish(model, released);
      scene.add(model);
      face(bounds.getSize(new T.Vector3()));
      fit();
      return true;
    },
    hide() {
      ticket++;
      if (model) model.removeFromParent();
      model = undefined;
    },
    turn(azimuth, elevation) {
      if (!model) return;
      const radius = camera.position.length();
      const theta = controls.getAzimuthalAngle() + azimuth;
      const phi = Math.min(Math.PI - .05, Math.max(.05, controls.getPolarAngle() + elevation));
      camera.position.set(radius * Math.sin(phi) * Math.sin(theta), radius * Math.cos(phi),
                          radius * Math.sin(phi) * Math.cos(theta));
      controls.update();
    },
  };
};
