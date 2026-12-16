(() => {
  'use strict';
  const games = window.cartridgeCatalog;
  const get = id => document.getElementById(id);
  const canvas = get('model');
  const poster = get('poster');
  const stage = get('stage');
  const status = get('status');
  const buttons = ['front', 'rear', 'zoomout', 'zoomin'].map(get);
  let download;
  let active, activeEntry, request = 0, model, renderer, scene, camera, controls, modelHeight, modelWidth, distance;
  let modelReady = false;
  const T = window.Cartridge3D;
  const loader = T && new T.GLTFLoader();

  // Reuse the page's asset revision for models and stills at pre-existing URLs.
  const revision = document.currentScript ? new URL(document.currentScript.src).search : '';
  const inspection = window.createCartridgeInspection('posters/', draw, revision);

  function draw() {
    if (renderer && modelReady) renderer.render(scene, camera);
  }

  function showStill(message) {
    modelReady = false;
    canvas.hidden = true;
    poster.hidden = false;
    inspection.updatePoster();
    buttons.forEach(button => { button.disabled = true; });
    if (active.backPoster) {
      get('front').disabled = get('rear').disabled = false;
      status.textContent = 'Use Front and Back to view both sides.';
    } else {
      status.textContent = message;
    }
  }

  function setCamera(rear = false) {
    if (!modelReady) return inspection.updatePoster(rear);
    const direction = rear ? new T.Vector3(-.29, -.16, -1) : new T.Vector3(.23, .13, 1);
    controls.target.set(0, 0, 0);
    camera.position.copy(direction.normalize().multiplyScalar(distance));
    camera.up.set(0, 1, 0);
    controls.update();
    draw();
  }

  function resize() {
    if (!renderer) return;
    const width = stage.clientWidth;
    const height = stage.clientHeight;
    if (!(width && height)) return;
    const lastDistance = distance;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    if (model) {
      distance = Math.max(modelHeight, modelWidth / camera.aspect) * 1.28 /
                 (2 * Math.tan(camera.fov * Math.PI / 360));
      controls.minDistance = distance * .45;
      controls.maxDistance = distance * 2.25;
      if (lastDistance) camera.position.multiplyScalar(distance / lastDistance);
      controls.update();
    }
    draw();
  }

  function zoom(factor) {
    if (!modelReady) return;
    const radius = Math.min(controls.maxDistance, Math.max(controls.minDistance,
                                      camera.position.length() * factor));
    camera.position.setLength(radius);
    controls.update();
    draw();
  }

  function orbit(azimuth, elevation) {
    if (!modelReady) return;
    const radius = camera.position.length();
    const theta = controls.getAzimuthalAngle() + azimuth;
    const phi = Math.min(Math.PI - .05, Math.max(.05, controls.getPolarAngle() + elevation));
    camera.position.set(radius * Math.sin(phi) * Math.sin(theta), radius * Math.cos(phi),
                        radius * Math.sin(phi) * Math.cos(theta));
    controls.update();
  }

  function setup() {
    const options = {antialias: true, alpha: true};
    const context = canvas.getContext('webgl2', options);
    if (!context) return;
    renderer = new T.WebGLRenderer({canvas, context, ...options});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.setClearColor(0, 0);
    renderer.toneMapping = T.ACESFilmicToneMapping;
    // Match the exposure and lights on the front page in shelf-cartridge.js.
    renderer.toneMappingExposure = .86;
    renderer.transmissionResolutionScale = .7;
    scene = new T.Scene();
    // The transmission pass needs a paper backdrop behind the transparent shells.
    const paper = document.createElement('canvas');
    paper.width = paper.height = 256;
    const paint = paper.getContext('2d');
    const wash = paint.createRadialGradient(114, 90, 12, 114, 90, 202);
    wash.addColorStop(0, '#f3ede0');
    wash.addColorStop(1, '#d5cfc3');
    paint.fillStyle = wash;
    paint.fillRect(0, 0, 256, 256);
    scene.background = new T.CanvasTexture(paper);
    scene.background.colorSpace = T.SRGBColorSpace;
    const studio = new T.RoomEnvironment();
    const pmrem = new T.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(studio, .035).texture;
    scene.environmentIntensity = .5;
    studio.dispose();
    pmrem.dispose();
    const light = new T.DirectionalLight(0xfff5e8, 1.35);
    light.position.set(-2.8, 3.3, 4.2);
    scene.add(light, new T.HemisphereLight(0xffffff, 0xd7bca8, .4));
    camera = new T.PerspectiveCamera(34, 1, .0005, 4);
    camera.position.set(0, 0, .15);
    controls = new T.OrbitControls(camera, canvas);
    controls.enablePan = false;
    controls.addEventListener('change', draw);
    new ResizeObserver(resize).observe(stage);
    resize();
  }

  function release(sceneModel) {
    if (!sceneModel) return;
    sceneModel.removeFromParent();
    const textures = new Set(), materials = new Set(), geometries = new Set();
    sceneModel.traverse(node => {
      if (node.geometry) geometries.add(node.geometry);
      if (node.material) for (const material of [].concat(node.material)) materials.add(material);
    });
    for (const material of materials) {
      for (const value of Object.values(material)) if (value && value.isTexture) textures.add(value);
      material.dispose();
    }
    for (const texture of textures) { texture.dispose(); texture.source.data?.close?.(); }
    for (const geometry of geometries) geometry.dispose();
  }

  async function select(slug, preferredMode) {
    const entry = games.find(item => item.slug === slug || item.alternate?.slug === slug || item.box === slug) || games[0];
    const game = entry.alternate?.slug === slug ? entry.alternate : entry;
    activeEntry = entry;
    const ticket = ++request;
    download?.abort();
    active = game;
    modelReady = false;
    release(model);
    model = undefined;
    distance = undefined;
    get('title').textContent = game.title;
    get('series').textContent = game.series;
    document.title = game.title + ' cartridge · The Color Pages';
    const shelfSlug = entry.box || entry.slug;
    get('shelf-link').href = '../?box=' + shelfSlug + '#shelf';
    get('mobile-choice').value = entry.slug;
    for (const item of get('games').children) item.setAttribute('aria-pressed', item.value === entry.slug);
    const builds = get('build-choice');
    builds.replaceChildren();
    get('build-switch').hidden = !entry.alternate;
    if (entry.alternate) {
      get('build-label').textContent = entry.edition ? 'Cartridge edition' : 'Game build';
      for (const version of [entry, entry.alternate]) {
        builds.append(new Option(version.edition || version.build, version.slug));
      }
      builds.value = game.slug;
    }
    poster.hidden = false;
    // A cartridge counts as released only when build.py says so; anything else stays opaque.
    inspection.select(game, preferredMode, window.cartridgeStatus?.[entry.slug] === 'released');
    canvas.hidden = true;
    buttons.forEach(button => { button.disabled = true; });
    if (!renderer) return showStill('Still image · 3D viewing requires WebGL 2.');
    status.textContent = 'Loading cartridge…';
    try {
      download = new AbortController();
      const modelUrl = game.modelUrl || 'models/' + (game.assetSlug || game.slug) + '.glb';
      const response = await fetch(modelUrl + revision, {signal: download.signal});
      if (!response.ok) throw new Error('The model file could not be loaded.');
      const bytes = await response.arrayBuffer();
      if (ticket !== request) return;
      const asset = await loader.parseAsync(bytes, '');
      if (ticket !== request) { release(asset.scene); return; }
      model = asset.scene;
      const bounds = new T.Box3().setFromObject(model);
      const size = bounds.getSize(new T.Vector3());
      model.position.sub(bounds.getCenter(new T.Vector3()));
      modelHeight = size.y;
      modelWidth = size.x;
      scene.add(model);
      inspection.attach(model);
      modelReady = true;
      resize();
      setCamera();
      poster.hidden = true;
      canvas.hidden = false;
      canvas.setAttribute('aria-label', game.title + ' 3D cartridge. Arrow keys rotate. Plus and minus zoom.');
      buttons.forEach(button => { button.disabled = false; });
      status.textContent = 'Drag to rotate · scroll or pinch to zoom';
    } catch (error) {
      if (ticket !== request) return;
      console.warn('Cartridge viewer:', error.message);
      showStill('Still image · 3D model unavailable.');
    }
  }

  function choose(slug) {
    if (slug === active?.slug) return;
    try { history.replaceState(null, '', '#' + slug); }
    catch { location.hash = slug; return; }
    const sameGame = activeEntry && (slug === activeEntry.slug || slug === activeEntry.alternate?.slug);
    select(slug, sameGame ? inspection.mode : undefined);
  }

  for (const game of games) {
    const button = document.createElement('button');
    button.type = 'button';
    button.value = game.slug;
    const swatch = document.createElement('span');
    swatch.className = 'swatch';
    swatch.style.background = game.shell;
    button.append(swatch, document.createTextNode(game.title));
    button.addEventListener('click', () => { if (game !== activeEntry) choose(game.slug); });
    get('games').append(button);
    get('mobile-choice').append(new Option(game.title, game.slug));
  }
  get('build-choice').addEventListener('change', event => choose(event.target.value));
  get('mobile-choice').addEventListener('change', event => choose(event.target.value));
  window.addEventListener('hashchange', () => select(location.hash.slice(1)));
  get('front').addEventListener('click', () => setCamera(false));
  get('rear').addEventListener('click', () => setCamera(true));
  get('zoomin').addEventListener('click', () => zoom(.82));
  get('zoomout').addEventListener('click', () => zoom(1 / .82));
  canvas.addEventListener('keydown', event => {
    const actions = {
      ArrowLeft: () => orbit(-.14, 0), ArrowRight: () => orbit(.14, 0),
      ArrowUp: () => orbit(0, -.14), ArrowDown: () => orbit(0, .14),
      '+': () => zoom(.82), '=': () => zoom(.82), '-': () => zoom(1 / .82),
      Home: () => setCamera(false), End: () => setCamera(true),
    };
    if (actions[event.key]) { event.preventDefault(); actions[event.key](); }
  });
  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault();
    request++;
    download?.abort();
    showStill('Still image · graphics context interrupted.');
  });
  canvas.addEventListener('webglcontextrestored', () => { if (active) select(active.slug, inspection.mode); });
  try { if (T) setup(); }
  catch (error) { renderer = null; console.warn('3D graphics unavailable:', error.message); }
  select(location.hash.slice(1) || games[0].slug);
})();
