'use strict';

window.createCartridgeInspection = function (posterRoot, redraw, revision = '') {
  const get = id => document.getElementById(id);
  const controls = [...get('inspection').querySelectorAll('input')];
  let active, mode, showBoard, applyFinish;

  function updatePoster(rear = false) {
    const poster = get('poster');
    let subdir = '';
    if (active.mapper && mode === 'opaque') subdir = 'opaque/';
    if (mode === 'board') subdir = 'boards/';
    const still = rear && active.backPoster ? active.backPoster : active.poster;
    const src = posterRoot + (still || subdir + (active.assetSlug || active.slug) + '.webp') + revision;
    if (poster.getAttribute('src') !== src) poster.src = src;
    poster.alt = active.title + (mode === 'board'
      ? ' circuit board with ' + active.mapper.toUpperCase() + ' mapper'
      : ' cartridge with ' + mode + ' shell' + (rear && active.backPoster ? ', back view' : ''));
  }

  function setMode(value) {
    mode = showBoard ? value : 'opaque';
    for (const control of controls) {
      control.checked = control.value === mode;
      control.disabled = !showBoard && control.value !== 'opaque';
    }
    get('finish').textContent = mode === 'board' ? 'Exposed circuit board'
      : mode === 'opaque' ? (active.opaqueFinish || active.finish) : active.finish;
    if (!get('poster').hidden) updatePoster();
    applyFinish?.(mode);
    redraw();
  }

  for (const control of controls) {
    control.addEventListener('change', () => { if (control.checked) setMode(control.value); });
  }

  return {
    // Only a released game with a known mapper shows its clear shell and board.
    select(game, preferredMode, released = true) {
      active = game;
      showBoard = Boolean(game.mapper) && released;
      applyFinish = undefined;
      get('inspection-bar').hidden = !game.mapper;
      const specs = get('specs');
      specs.replaceChildren();
      const facts = [];
      if (game.mapper) facts.push(['Mapper', game.mapper.toUpperCase()]);
      if (game.romKiB != null) facts.push(['ROM', game.romKiB + ' KiB']);
      if (game.ramKiB != null) facts.push(['RAM', game.ramKiB + ' KiB']);
      if (game.headerType != null) {
        const code = typeof game.headerType === 'number'
          ? '0x' + game.headerType.toString(16).toUpperCase().padStart(2, '0') : game.headerType;
        facts.push(['ROM header', code]);
      }
      if (game.features) facts.push(['Header features', game.features]);
      if (game.build) facts.push(['Build', game.build]);
      specs.hidden = !facts.length;
      for (const [name, value] of facts) {
        const group = document.createElement('div');
        const term = document.createElement('dt');
        term.textContent = name;
        const detail = document.createElement('dd');
        detail.textContent = value;
        group.append(term, detail);
        specs.append(group);
      }
      get('hardware-note').textContent = game.hardwareNote || '';
      get('hardware-note').hidden = !game.hardwareNote;
      get('layout-note').hidden = !showBoard;
      get('release-note').hidden = showBoard || !game.mapper;
      setMode(preferredMode || (showBoard ? 'clear' : 'opaque'));
    },
    attach(root) {
      applyFinish = window.createCartridgeFinish(root);
      applyFinish(mode);
    },
    updatePoster,
    get mode() { return mode; },
  };
};
