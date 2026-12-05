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
  let active, request = 0, model, renderer, scene, camera, controls, modelHeight, modelWidth, distance;
  let modelReady = false;
  const T = window.Cartridge3D;
  const loader = T && new T.GLTFLoader();

  function draw() {
    if (renderer && modelReady) renderer.render(scene, camera);
  }

  function setCamera(rear = false) {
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
    renderer = new T.WebGLRenderer({canvas, antialias: true, alpha: true});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.setClearColor(0, 0);
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.07;
    renderer.transmissionResolutionScale = .7;
    scene = new T.Scene();
    // Include the paper sweep in the transmission pass for the two clear shells.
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
    scene.environmentIntensity = .88;
    studio.dispose();
    pmrem.dispose();
    const light = new T.DirectionalLight(0xfff5e8, 1.7);
    light.position.set(-2.8, 3.3, 4.2);
    scene.add(light, new T.HemisphereLight(0xffffff, 0xd7bca8, .8));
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

  async function select(slug) {
    const game = games.find(item => item.slug === slug) || games[0];
    const ticket = ++request;
    download?.abort();
    active = game;
    modelReady = false;
    release(model);
    model = undefined;
    distance = undefined;
    get('title').textContent = game.title;
    get('series').textContent = game.series;
    get('finish').textContent = game.finish;
    document.title = game.title + ' cartridge · The Color Pages';
    const shelfSlug = game.slug === 'prism-sudoku' ? 'prism' : game.slug;
    get('shelf-link').href = '../?box=' + shelfSlug + '#shelf';
    get('mobile-choice').value = game.slug;
    for (const item of get('games').children) item.setAttribute('aria-pressed', item.value === game.slug);
    poster.alt = game.title + ' cartridge, front view';
    poster.src = 'posters/' + game.slug + '.webp';
    poster.hidden = false;
    canvas.hidden = true;
    buttons.forEach(button => { button.disabled = true; });
    if (!renderer) { status.textContent = 'Front render · 3D viewing requires WebGL 2.'; return; }
    status.textContent = 'Loading cartridge…';
    try {
      download = new AbortController();
      const response = await fetch('models/' + game.slug + '.glb', {signal: download.signal});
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
      modelReady = false;
      console.warn('Cartridge viewer:', error.message);
      status.textContent = 'Front render · 3D model unavailable.';
    }
  }

  function choose(slug) {
    if (slug === active?.slug) return;
    history.replaceState(null, '', '#' + slug);
    select(slug);
  }

  for (const game of games) {
    const button = document.createElement('button');
    button.type = 'button';
    button.value = game.slug;
    const swatch = document.createElement('span');
    swatch.className = 'swatch';
    swatch.style.background = game.shell;
    button.append(swatch, document.createTextNode(game.title));
    button.addEventListener('click', () => choose(game.slug));
    get('games').append(button);
    get('mobile-choice').append(new Option(game.title, game.slug));
  }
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
    modelReady = false;
    canvas.hidden = true;
    poster.hidden = false;
    buttons.forEach(button => { button.disabled = true; });
    status.textContent = 'Front render · graphics context interrupted.';
  });
  canvas.addEventListener('webglcontextrestored', () => { if (active) select(active.slug); });
  try { if (T) setup(); }
  catch (error) { renderer = null; console.warn('3D graphics unavailable:', error.message); }
  select(location.hash.slice(1) || games[0].slug);
})();
