"use strict";

(() => {
  const now = new Date();
  const today = document.getElementById("today");
  if (today) {
    today.textContent = now.toLocaleDateString("en-US", {
      weekday: "long", year: "numeric", month: "long", day: "numeric"
    });
  }

  // Give each page a different closing line, keeping it still while the reader is there.
  const mottos = document.querySelectorAll(".colophon-motto span");
  if (mottos.length > 1) {
    let pick = 0;
    try {
      const key = "the-color-pages.nextMotto";
      const next = Number(localStorage.getItem(key));
      if (mottos[next]) pick = next;
      localStorage.setItem(key, (pick + 1) % mottos.length);
    } catch {
      pick = Math.floor(Math.random() * mottos.length);
    }
    mottos.forEach((motto, index) => { motto.hidden = index !== pick; });
  }

  // Pins expire at the start of their date in the same local time as the masthead.
  const stories = [...document.querySelectorAll("#feature .feature-story")];
  if (stories.length > 1) {
    const pinned = stories.find(({ dataset }) =>
      dataset.pinUntil && now < new Date(`${dataset.pinUntil}T00:00:00`));
    const pick = pinned || stories[Math.floor(Math.random() * stories.length)];
    stories.forEach((story) => { story.hidden = story !== pick; });
    const entry = document.querySelector('.index a[href="#feature"]');
    if (entry && pick.dataset.index) entry.textContent = pick.dataset.index;
  }

  // Inside starts folded on a phone, so the news comes first; it opens with a tap.
  const fold = document.querySelector(".index-fold");
  const wide = matchMedia("(min-width: 721px)");
  const setFold = () => { if (fold) fold.open = wide.matches; };
  setFold();
  wide.addEventListener("change", setFold);
  fold?.addEventListener("toggle", () => { if (wide.matches && !fold.open) fold.open = true; });

  // Section menus: one open at a time. Picking a link, clicking elsewhere, tabbing away or Escape closes them.
  const menus = [...document.querySelectorAll(".sections details.menu")];
  menus.forEach((menu) => {
    menu.addEventListener("toggle", () => {
      if (menu.open) menus.forEach((other) => { if (other !== menu) other.open = false; });
    });
  });
  document.addEventListener("click", (event) => {
    const picked = event.target.closest(".menu-panel a");
    menus.forEach((menu) => { if (menu.open && (picked || !menu.contains(event.target))) menu.open = false; });
  });
  menus.forEach((menu) => {
    menu.addEventListener("focusout", (event) => {
      if (menu.open && event.relatedTarget && !menu.contains(event.relatedTarget)) menu.open = false;
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    const open = menus.find((menu) => menu.open);
    if (!open) return;
    open.open = false;
    open.querySelector("summary").focus();
  });

  // C3 The Box Shelf: clicking a spine pulls that box off the shelf and turns it to face the reader,
  // in front of the shelf. Clicking it again, Escape, or clicking the shelf around it puts it back.
  const shelf = document.querySelector(".shelf");
  if (shelf) {
    const row = shelf.querySelector(".shelf-row");
    const section = shelf.closest(".shelf-sec") || shelf;
    const captions = [...shelf.querySelectorAll(".shelf-caption [data-box]")];
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    let open = null;
    // How the box out front is turned: dragging, swiping or the arrow keys spin it.
    let yaw = -12, pitch = 0;

    // Use each carton's proportions to fit the open box to the screen independently of shelf size.
    const poses = (button) => {
      const carton = button.querySelector(".carton");
      const ratio = carton.offsetWidth / carton.offsetHeight;
      const h = button.offsetHeight, w = h * ratio;
      const k = `scale3d(${h / carton.offsetHeight}, ${h / carton.offsetHeight}, ${h / carton.offsetHeight})`;
      const r = row.getBoundingClientRect(), b = button.getBoundingClientRect();
      const P = parseFloat(getComputedStyle(row).perspective) || 1300;
      const board = parseFloat(getComputedStyle(shelf).getPropertyValue("--board")) || 14;
      const target = Math.min(window.innerWidth < 721 ? 300 : 360, window.innerHeight * 0.6,
        r.width * (ratio > 1 ? 0.85 : 0.75) / ratio);
      const scale = target / h;
      // On a wide box, hold the nearest end at reading distance as the spine comes around.
      // Otherwise perspective brings that edge over the caption halfway through the turn.
      const reach = ratio > 1 ? w / 2 * Math.abs(Math.sin(yaw * Math.PI / 180)) : 0;
      const z = P * (1 - 1 / scale) - reach;
      // Positions relative to the perspective origin (top center of the row), before scaling.
      const sx = b.left + b.width / 2 - (r.left + r.width / 2);
      const sy = b.top + h / 2 - r.top;
      const rest = r.height - board - target / 2 - 4;
      return {
        home: `translate3d(0px, 0px, ${-w / 2}px) rotateY(90deg) rotateX(0deg) ${k}`,
        out: `translate3d(0px, ${-h * 0.06}px, ${w * 0.62}px) rotateY(90deg) rotateX(0deg) ${k}`,
        front: `translate3d(${-sx}px, ${rest / scale - sy}px, ${z}px) rotateY(${yaw}deg) rotateX(${pitch}deg) ${k}`
      };
    };

    // The light: one lamp above and to the left of the reader. Each panel is shaded by how far it
    // turns from the lamp, and the spot gloss shines where the lamp's reflection would land, so the
    // varnish slides across the titles as the box turns. The box's own transform says where every
    // panel faces, mid-animation too.
    const unit = (x, y, z) => { const l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l]; };
    const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const LAMP = unit(-0.35, -0.5, 0.8);
    const HALF = unit(LAMP[0], LAMP[1], LAMP[2] + 1);
    // Each panel's outward normal and its own across and down directions, as the carton is built.
    const PANELS = {
      "f-front": [[0, 0, 1], [1, 0, 0], [0, 1, 0]], "f-back": [[0, 0, -1], [-1, 0, 0], [0, 1, 0]],
      "f-left": [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], "f-right": [[1, 0, 0], [0, 0, -1], [0, 1, 0]],
      "f-top": [[0, -1, 0], [1, 0, 0], [0, 0, 1]], "f-bottom": [[0, 1, 0], [1, 0, 0], [0, 0, -1]]
    };
    // The lamp is over the reader's hands: it lights the box taken down. Boxes on the shelf sit in
    // the room's dim light (--lamp-idle on .shelf, 0 = lamp off for them, 1 = fully lit), evenly
    // shaded and without the gloss shine.
    const idle = () => {
      const v = parseFloat(getComputedStyle(shelf).getPropertyValue("--lamp-idle"));
      return Number.isFinite(v) ? v : 0.35;
    };
    const ROOM = 0.3;
    // The lamp comes up as a box leaves the shelf and fades as it goes back.
    const fades = new Map();
    const lampFor = (button) => {
      const target = button === open ? 1 : idle();
      const f = fades.get(button);
      if (!f) return target;
      const t = Math.min(1, (performance.now() - f.t0) / 600);
      if (t >= 1) fades.delete(button);
      return f.from + (target - f.from) * t * (2 - t);
    };
    const fadeLamp = (button, wasLit) => {
      if (still.matches) return;
      fades.set(button, { from: wasLit, t0: performance.now() });
    };
    const light = (button) => {
      const power = lampFor(button);
      const carton = button.querySelector(".carton");
      const t = getComputedStyle(carton).transform;
      const m = new DOMMatrix(t === "none" ? undefined : t);
      const turn = (v) => { const p = m.transformPoint(new DOMPoint(v[0], v[1], v[2], 0)); return unit(p.x, p.y, p.z); };
      carton.querySelectorAll(".face").forEach((face) => {
        const panel = PANELS[[...face.classList].find((c) => PANELS[c])];
        if (!panel) return;
        const [n, u, v] = panel.map(turn);
        const lit = dot(n, LAMP), h = dot(n, HALF);
        const shade = Math.min(0.4, Math.max(0, 0.66 - lit) * 0.42);
        face.style.setProperty("--shade", (power * shade + (1 - power) * ROOM).toFixed(3));
        if (!face.querySelector(".gloss")) return;
        const off = (a) => Math.max(-1.6, Math.min(1.6, dot(HALF, a) / Math.max(h, 0.2)));
        face.style.setProperty("--gx", `${(50 + off(u) * 105).toFixed(1)}%`);
        face.style.setProperty("--gy", `${(50 + off(v) * 105).toFixed(1)}%`);
        face.style.setProperty("--gi", (power * Math.max(0, h) ** 4).toFixed(3));
      });
    };
    // While a box moves, relight it every frame; a box at rest keeps its light.
    const moving = new Map();
    let frame = 0;
    const relight = () => {
      const now = performance.now();
      moving.forEach((until, button) => { light(button); if (until < now) moving.delete(button); });
      frame = moving.size ? requestAnimationFrame(relight) : 0;
    };
    const lightWhileMoving = (button, ms) => {
      moving.set(button, performance.now() + ms);
      if (!frame) frame = requestAnimationFrame(relight);
    };
    row.querySelectorAll(".shelf-box").forEach(light);

    const move = (button, to) => {
      const carton = button.querySelector(".carton");
      const p = poses(button);
      const from = getComputedStyle(carton).transform;
      carton.getAnimations().forEach((a) => a.cancel());
      const end = to === "front" ? p.front : p.home;
      carton.style.transform = end;
      lightWhileMoving(button, still.matches ? 0 : 950);
      if (still.matches) return;
      // Out first, then over and around to the front; the reverse going home.
      const frames = to === "front"
        ? [{ transform: from, easing: "ease-out" }, { transform: p.out, offset: 0.32, easing: "cubic-bezier(.4,0,.2,1)" }, { transform: end }]
        : [{ transform: from, easing: "cubic-bezier(.4,0,.2,1)" }, { transform: p.out, offset: 0.68, easing: "ease-in" }, { transform: end }];
      carton.animate(frames, { duration: 900 });
    };

    const putBack = (keepCaption = false) => {
      if (!open) return;
      const button = open;
      fadeLamp(button, lampFor(button));
      open = null;
      drag = null;
      button.setAttribute("aria-pressed", "false");
      button.closest(".shelf-slot").classList.remove("is-out");
      move(button, "home");
      // Back on the shelf, the slot's own hover lift takes over again.
      setTimeout(() => { if (open !== button) button.querySelector(".carton").removeAttribute("style"); }, still.matches ? 0 : 920);
      if (keepCaption) return;
      section.classList.remove("is-inspecting");
      captions.forEach((c) => { c.hidden = true; });
    };

    // "Switch to cartridge": the box goes back on the shelf and its cartridge takes its place out
    // front, in 3D (cartridges/shelf-cartridge.js, loaded the first time). The still shows until
    // the model is ready, and stays if the browser can't draw it. "Switch to box" trades back.
    const cart = shelf.querySelector(".shelf-cart");
    const cartStill = cart?.querySelector(".shelf-cart-still");
    const cartCanvas = cart?.querySelector("canvas");
    let cartFor = null, viewer = null;
    const load = (src) => new Promise((done, fail) => {
      const script = document.createElement("script");
      script.src = src; script.onload = done; script.onerror = fail;
      document.head.append(script);
    });
    const getViewer = () => viewer || (viewer = load(cart.dataset.runtime)
      .then(() => load(cart.dataset.script))
      .then(() => window.createShelfCartridge(cartCanvas))
      .catch(() => null));
    const placeCart = () => {
      const r = row.getBoundingClientRect();
      const h = Math.min(window.innerWidth < 721 ? 300 : 360, window.innerHeight * 0.6, r.width * 0.75 * 122 / 96);
      cart.style.setProperty("--cart-h", `${Math.round(h)}px`);
    };
    const captionFor = (button) => captions.find((c) => c.dataset.box === button.dataset.box);
    const setSwitch = (caption, toBox) => {
      const link = caption?.querySelector(".shelf-switch");
      const art = caption?.querySelector(".art");
      if (!link) return;
      link.textContent = toBox ? "Switch to box" : "Switch to cartridge";
      if (art && art.dataset.boxArt) {
        if (!art.dataset.cartArt) art.dataset.cartArt = art.getAttribute("src");
        art.src = toBox ? art.dataset.boxArt : art.dataset.cartArt;
        art.alt = art.alt.replace(/ (cartridge|box)$/, toBox ? " box" : " cartridge");
      }
    };
    // Proof cartridges also have a studio view every ten degrees. Keep them turnable when
    // WebGL is unavailable. Fetch an angle only when the reader turns the cartridge to it.
    let stillSpin = null;
    const turnStill = (angle) => {
      const spin = stillSpin;
      spin.angle = angle;
      const frame = (Math.round(angle / 10) % 36 + 36) % 36;
      if (frame === spin.frame) return;
      spin.frame = frame;
      const image = new Image();
      image.onload = () => {
        if (stillSpin === spin && frame === spin.frame) cartStill.src = image.src;
      };
      image.src = spin.path + String(frame).padStart(2, "0") + ".webp";
    };
    cartCanvas?.addEventListener("pointerdown", (event) => {
      if (!stillSpin || event.button !== 0) return;
      cartCanvas.setPointerCapture(event.pointerId);
      stillSpin.start = stillSpin.angle - event.clientX;
    });
    cartCanvas?.addEventListener("pointermove", (event) => {
      if (stillSpin && cartCanvas.hasPointerCapture(event.pointerId)) turnStill(stillSpin.start + event.clientX);
    });
    const hideCart = () => {
      if (!cartFor) return;
      stillSpin = null;
      setSwitch(captionFor(cartFor), false);
      cartFor = null;
      cart.hidden = true;
      cart.classList.remove("is-ready");
      viewer?.then((v) => v?.hide());
    };
    const showCart = (button) => {
      const caption = captionFor(button);
      const link = caption?.querySelector(".shelf-switch");
      if (!cart || !link) return false;
      putBack(true);
      cartFor = button;
      setSwitch(caption, true);
      cartStill.src = caption.querySelector(".art").dataset.cartArt || caption.querySelector(".art").src;
      cartStill.alt = `${caption.querySelector("h3").textContent} cartridge`;
      placeCart();
      cart.classList.remove("is-ready");
      cart.hidden = false;
      getViewer()
        .then((v) => v && v.show(link.dataset.model, link.dataset.released === "true"))
        .catch(() => false)
        .then((drawn) => {
          if (cartFor !== button) return;
          if (drawn) cart.classList.add("is-ready");
          else if (link.dataset.spin) stillSpin = {path: link.dataset.spin, angle: 20};
        });
      return true;
    };
    const closeAll = () => {
      if (cartFor) {
        hideCart();
        section.classList.remove("is-inspecting");
        captions.forEach((c) => { c.hidden = true; });
      }
      putBack();
    };
    cartCanvas?.addEventListener("keydown", (event) => {
      if (stillSpin && ["ArrowRight", "ArrowLeft"].includes(event.key)) {
        event.preventDefault();
        turnStill(stillSpin.angle + (event.key === "ArrowRight" ? 30 : -30));
        return;
      }
      const arrows = { ArrowLeft: [-0.3, 0], ArrowRight: [0.3, 0], ArrowUp: [0, -0.2], ArrowDown: [0, 0.2] };
      if (!arrows[event.key]) return;
      event.preventDefault();
      viewer?.then((v) => v?.turn(...arrows[event.key]));
    });

    // Shelf boxes print their front and back from small copies; the full faces load when a box
    // is about to come down (hover or focus) or comes down.
    const fullFaces = (button) => button.querySelectorAll("img[data-full]").forEach((image) => {
      image.src = image.dataset.full;
      image.removeAttribute("data-full");
    });
    row.querySelectorAll(".shelf-box").forEach((button) => {
      button.addEventListener("pointerenter", () => fullFaces(button), { once: true });
      button.addEventListener("focus", () => fullFaces(button), { once: true });
    });

    const takeDown = (button) => {
      fullFaces(button);
      hideCart();
      putBack();
      fadeLamp(button, lampFor(button));
      open = button;
      yaw = -12; pitch = 0;
      button.setAttribute("aria-pressed", "true");
      button.closest(".shelf-slot").classList.add("is-out");
      section.classList.add("is-inspecting");
      move(button, "front");
      captions.forEach((c) => { c.hidden = c.dataset.box !== button.dataset.box; });
    };

    // Turn the box out front: drag with a mouse, swipe on a phone. A drag doesn't count as the
    // click that puts the box back.
    const turn = (dYaw, dPitch) => {
      yaw += dYaw;
      pitch = Math.max(-35, Math.min(35, pitch + dPitch));
      const carton = open.querySelector(".carton");
      carton.getAnimations().forEach((a) => a.cancel());
      carton.style.transform = poses(open).front;
      light(open);
    };
    let drag = null, dragged = false;
    shelf.addEventListener("pointerdown", (event) => {
      if (!open || !open.contains(event.target) || event.button > 0) return;
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: 0 };
      dragged = false;
    });
    shelf.addEventListener("pointermove", (event) => {
      if (!drag || event.pointerId !== drag.id || !open) return;
      const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
      drag.moved += Math.abs(dx) + Math.abs(dy);
      drag.x = event.clientX; drag.y = event.clientY;
      if (drag.moved < 6) return;
      if (!dragged) { dragged = true; open.querySelector(".carton").setPointerCapture?.(event.pointerId); }
      turn(dx * 0.55, -dy * 0.35);
    });
    const endDrag = (event) => { if (drag && event.pointerId === drag.id) drag = null; };
    // Releases anywhere end a drag, even outside the shelf.
    window.addEventListener("pointerup", endDrag);
    window.addEventListener("pointercancel", endDrag);
    shelf.addEventListener("dragstart", (event) => event.preventDefault());

    shelf.addEventListener("click", (event) => {
      const swap = event.target.closest(".shelf-switch, .shelf-thumb");
      if (swap) {
        if (cartFor) { event.preventDefault(); takeDown(cartFor); }
        else if (open && showCart(open)) event.preventDefault();
        return;
      }
      if (event.target.closest(".shelf-caption")) return;
      // Dragging the cartridge turns it; clicks on it don't put anything away.
      if (cart && cart.contains(event.target)) return;
      if (dragged) { dragged = false; return; }
      const button = event.target.closest(".shelf-box");
      if (!button) return closeAll();
      if (button === open) putBack(); else takeDown(button);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && (open || cartFor)) { const b = open || cartFor; closeAll(); b.focus(); return; }
      // With the box out and its spine focused, the arrow keys turn it a quarter at a time.
      const arrows = { ArrowLeft: [-90, 0], ArrowRight: [90, 0], ArrowUp: [0, 20], ArrowDown: [0, -20] };
      if (open && document.activeElement === open && arrows[event.key]) {
        event.preventDefault();
        turn(...arrows[event.key]);
      }
    });
    const openLinkedBox = () => {
      const slug = new URLSearchParams(location.search).get("box");
      const button = [...row.querySelectorAll(".shelf-box")].find((b) => b.dataset.box === slug);
      if (button && button !== open) takeDown(button);
    };
    document.addEventListener("click", (event) => {
      if (shelf.contains(event.target)) return;
      // Following the same box link twice only scrolls to the fragment. Reopen it here as well.
      const link = event.target.closest("a.work-box");
      if (link && link.search === location.search && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
        openLinkedBox();
      } else if (open || cartFor) closeAll();
    });
    window.addEventListener("resize", () => {
      if (cartFor) placeCart();
      if (open) { open.querySelector(".carton").style.transform = poses(open).front; light(open); }
    });
    if (location.hash === "#shelf") openLinkedBox();
  }

  const root = document.documentElement;
  const toggle = document.getElementById("edition-toggle");
  if (!toggle) return;

  function render() {
    const bw = root.classList.contains("bw");
    toggle.setAttribute("aria-pressed", String(bw));
    toggle.textContent = bw ? "Color edition" : "Black & white edition";
  }

  toggle.addEventListener("click", () => {
    const bw = root.classList.toggle("bw");
    try { localStorage.setItem("edition", bw ? "bw" : "color"); } catch (e) {}
    render();
  });
  render();
})();
