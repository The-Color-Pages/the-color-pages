"use strict";

(() => {
  const today = document.getElementById("today");
  if (today) {
    today.textContent = new Date().toLocaleDateString("en-US", {
      weekday: "long", year: "numeric", month: "long", day: "numeric"
    });
  }

  // The Weekend Feature (B1) prints every story; show one at random on each load.
  const stories = [...document.querySelectorAll("#feature .feature-story")];
  if (stories.length > 1) {
    const pick = stories[Math.floor(Math.random() * stories.length)];
    stories.forEach((story) => { story.hidden = story !== pick; });
  }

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

    // The box out front is always the same size, whatever the shelf holds: about 400px tall on a
    // desktop and 300px on a phone, never taller than 60% of the window. Perspective scales a box by
    // P / (P - z), so the depth sets the size and the offsets put it over the middle of the shelf.
    const poses = (button) => {
      const carton = button.querySelector(".carton");
      const h = button.offsetHeight, w = h * 96 / 122;
      const k = `scale3d(${h / carton.offsetHeight}, ${h / carton.offsetHeight}, ${h / carton.offsetHeight})`;
      const r = row.getBoundingClientRect(), b = button.getBoundingClientRect();
      const P = parseFloat(getComputedStyle(row).perspective) || 1300;
      const board = parseFloat(getComputedStyle(shelf).getPropertyValue("--board")) || 14;
      const target = Math.min(window.innerWidth < 721 ? 300 : 360, window.innerHeight * 0.6, r.width * 0.75 * 122 / 96);
      const scale = target / h;
      const z = P * (1 - 1 / scale);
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

    const putBack = () => {
      if (!open) return;
      const button = open;
      fadeLamp(button, lampFor(button));
      open = null;
      drag = null;
      button.setAttribute("aria-pressed", "false");
      button.closest(".shelf-slot").classList.remove("is-out");
      section.classList.remove("is-inspecting");
      move(button, "home");
      // Back on the shelf, the slot's own hover lift takes over again.
      setTimeout(() => { if (open !== button) button.querySelector(".carton").removeAttribute("style"); }, still.matches ? 0 : 920);
      captions.forEach((c) => { c.hidden = true; });
    };

    const takeDown = (button) => {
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
      if (event.target.closest(".shelf-caption")) return;
      if (dragged) { dragged = false; return; }
      const button = event.target.closest(".shelf-box");
      if (!button) return putBack();
      if (button === open) putBack(); else takeDown(button);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && open) { const b = open; putBack(); b.focus(); return; }
      // With the box out and its spine focused, the arrow keys turn it a quarter at a time.
      const arrows = { ArrowLeft: [-90, 0], ArrowRight: [90, 0], ArrowUp: [0, 20], ArrowDown: [0, -20] };
      if (open && document.activeElement === open && arrows[event.key]) {
        event.preventDefault();
        turn(...arrows[event.key]);
      }
    });
    document.addEventListener("click", (event) => { if (open && !shelf.contains(event.target)) putBack(); });
    window.addEventListener("resize", () => {
      if (open) { open.querySelector(".carton").style.transform = poses(open).front; light(open); }
    });
    if (location.hash === "#shelf") {
      const slug = new URLSearchParams(location.search).get("box");
      const button = [...row.querySelectorAll(".shelf-box")].find((b) => b.dataset.box === slug);
      if (button) takeDown(button);
    }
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
