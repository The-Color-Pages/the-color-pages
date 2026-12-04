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
