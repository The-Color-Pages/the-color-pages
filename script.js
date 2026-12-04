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
    const captions = [...shelf.querySelectorAll(".shelf-caption [data-box]")];
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    let open = null;

    const poses = (button) => {
      const carton = button.querySelector(".carton");
      const w = carton.offsetWidth, h = carton.offsetHeight;
      const r = row.getBoundingClientRect(), s = button.getBoundingClientRect();
      const dx = r.left + r.width / 2 - (s.left + s.width / 2);
      const near = Math.min(h * 1.5, 340);
      return {
        home: `translate3d(0px, 0px, ${-w / 2}px) rotateY(90deg)`,
        out: `translate3d(0px, ${-h * 0.06}px, ${w * 0.62}px) rotateY(90deg)`,
        front: `translate3d(${dx}px, ${-h * 0.22}px, ${near}px) rotateY(-12deg)`
      };
    };

    const move = (button, to) => {
      const carton = button.querySelector(".carton");
      const p = poses(button);
      const from = getComputedStyle(carton).transform;
      carton.getAnimations().forEach((a) => a.cancel());
      const end = to === "front" ? p.front : p.home;
      carton.style.transform = end;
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
      open = null;
      button.setAttribute("aria-pressed", "false");
      button.closest(".shelf-slot").classList.remove("is-out");
      move(button, "home");
      // Back on the shelf, the slot's own hover lift takes over again.
      setTimeout(() => { if (open !== button) button.querySelector(".carton").removeAttribute("style"); }, still.matches ? 0 : 920);
      captions.forEach((c) => { c.hidden = true; });
    };

    const takeDown = (button) => {
      putBack();
      open = button;
      button.setAttribute("aria-pressed", "true");
      button.closest(".shelf-slot").classList.add("is-out");
      move(button, "front");
      captions.forEach((c) => { c.hidden = c.dataset.box !== button.dataset.box; });
    };

    shelf.addEventListener("click", (event) => {
      const button = event.target.closest(".shelf-box");
      if (!button) return putBack();
      if (button === open) putBack(); else takeDown(button);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && open) { const b = open; putBack(); b.focus(); }
    });
    document.addEventListener("click", (event) => { if (open && !shelf.contains(event.target)) putBack(); });
    window.addEventListener("resize", () => {
      if (open) open.querySelector(".carton").style.transform = poses(open).front;
    });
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
