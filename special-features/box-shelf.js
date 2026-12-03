(() => {
  "use strict";

  const base = new URL(".", document.currentScript.src);
  // Carry the page's ?v= cache stamp to the stylesheet, so they update together.
  const stamp = new URL(document.currentScript.src).search;
  const tag = "color-pages-special-shelf";
  if (!window.customElements || customElements.get(tag)) return;
  /* Print catalogue begins. */
  const games = [
  {
    "slug": "lefty-taxi",
    "title": "Lefty Taxi",
    "ink": "#F7941D",
    "back": "Kit is waving outside the record shop. Hold the throttle to go straight, then lift at the junction for the diner. Drop Kit at the checkered flag and follow dispatch to the next fare.",
    "facts": [
      "On the meter — Clock in for 75 seconds. Every delivery buys you more time.",
      "Close call — Slip past oncoming traffic for a three-dollar bonus."
    ]
  },
  {
    "slug": "excitebird",
    "title": "Excitebird",
    "ink": "#2E3192",
    "back": "Carry speed into the loop and ride the inside rail. Launch from a ramp, tuck into a flip and line up both wheels with the landing. Lose the bike and you’re on foot until you reach another.",
    "facts": [
      "Stage Tour — Land four flips in Kestrel Quarry and ride five loops on Velvet Circuit.",
      "Wing token — Catch a wing to glide. Each tap of A gives you another wingbeat."
    ]
  }
];
  /* Print catalogue ends. */
  const faces = [
    ["front", "front"], ["back", "back"], ["side left", "spine-left"],
    ["side right", "spine-right"], ["end top", "top"], ["end bottom", "bottom"]
  ];
  const imageURL = (game, face) => new URL(`assets/${game.slug}/${face}.webp`, base).href;
  const defaultYaw = 23, defaultPitch = -14;
  const clampPitch = value => Math.max(-90, Math.min(90, value));

  class ColorPagesShelf extends HTMLElement {
    connectedCallback() {
      if (!this.shadowRoot) this.build();
      if (this.inView) return;
      if (!("IntersectionObserver" in window)) return this.activate();
      this.observer = new IntersectionObserver(entries => {
        if (entries.some(entry => entry.isIntersecting)) this.activate();
      }, { rootMargin: "180px" });
      this.observer.observe(this);
    }

    disconnectedCallback() { this.observer?.disconnect(); }

    build() {
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <link rel="stylesheet">
        <slot></slot>
        <section class="shelf" aria-labelledby="shelf-heading" hidden>
          <div class="catalog">
            <h2 id="shelf-heading">Special Features</h2>
            <p class="intro">Game Boy Color boxes · 96 × 122 × 20 mm</p>
            <div class="games" role="group" aria-label="Choose a game"></div>
            <details>
              <summary>Read the box back</summary>
              <p class="description"></p><ul class="facts"></ul>
            </details>
          </div>
          <figure>
            <div class="stage" role="group" aria-label="Game box">
              <img class="poster" loading="lazy" alt="">
              <div class="scene" aria-hidden="true" hidden><div class="carton"></div></div>
            </div>
            <figcaption>
              <div class="tools" role="group" aria-label="Rotate the box" hidden>
                <button type="button" data-view="left" aria-label="Turn left one quarter">← Turn</button>
                <button type="button" data-view="front">Front</button>
                <button type="button" data-view="back">Back</button>
                <button type="button" data-view="right" aria-label="Turn right one quarter">Turn →</button>
              </div>
              <p class="instructions" id="spin-help" hidden>Drag to turn. With the box focused, use the arrow keys to turn or tilt.</p>
              <p class="feedback" role="status" hidden></p>
              <span class="sr" aria-live="polite" aria-atomic="true"></span>
            </figcaption>
          </figure>
        </section>`;
      const $ = selector => root.querySelector(selector);
      this.$ = $;
      this.stage = $(".stage");
      this.carton = $(".carton");
      const stylesheet = $("link");
      stylesheet.addEventListener("load", () => {
        $("slot").hidden = true;
        $(".shelf").hidden = false;
      }, { once: true });
      stylesheet.href = new URL("box-shelf.css" + stamp, base).href;
      for (const game of games) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "game";
        button.style.setProperty("--game-ink", game.ink);
        button.textContent = game.title;
        button.setAttribute("aria-label", game.title);
        button.addEventListener("click", () => this.select(game));
        $(".games").append(button);
      }
      for (const button of root.querySelectorAll("[data-view]")) {
        button.addEventListener("click", () => this.goTo(button.dataset.view));
      }
      this.stage.addEventListener("pointerdown", event => this.startDrag(event));
      this.stage.addEventListener("pointermove", event => this.drag(event));
      for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
        this.stage.addEventListener(event, () => this.endDrag());
      }
      this.stage.addEventListener("keydown", event => this.key(event));
      this.select(games[0]);
    }

    activate() {
      this.observer?.disconnect();
      this.inView = true;
      this.loadFaces();
    }

    select(game) {
      if (game === this.game) return;
      this.endDrag();
      this.game = game;
      this.request = Symbol();
      this.yaw = defaultYaw;
      this.pitch = defaultPitch;
      this.updatePose(false);
      this.ready(false);
      const $ = this.$;
      this.stage.setAttribute("aria-label", game.title + " box");
      $(".poster").alt = `${game.title} box, viewed from the front, spine and top`;
      $(".poster").src = imageURL(game, "poster");
      $(".feedback").hidden = true;
      $(".sr").textContent = "";
      $(".description").textContent = game.back;
      $(".facts").replaceChildren(...game.facts.map(fact => {
        const li = document.createElement("li");
        li.textContent = fact;
        return li;
      }));
      this.shadowRoot.querySelectorAll(".game").forEach((button, i) => {
        button.setAttribute("aria-pressed", String(games[i] === game));
      });
      if (this.inView) this.loadFaces();
    }

    async loadFaces() {
      const game = this.game, request = this.request;
      if (!CSS.supports("transform-style", "preserve-3d")) return;
      try {
        const textures = await Promise.all(faces.map(([className, file]) => {
          const image = new Image();
          image.className = "face " + className;
          image.alt = "";
          image.draggable = false;
          return new Promise((resolve, reject) => {
            image.onload = () => resolve(image);
            image.onerror = reject;
            image.src = imageURL(game, file);
          });
        }));
        if (request !== this.request) return;
        this.carton.replaceChildren(...textures);
        this.ready(true);
      } catch {
        if (request !== this.request) return;
        const feedback = this.$(".feedback");
        feedback.textContent = "Showing the still image. The rotating view couldn’t load.";
        feedback.hidden = false;
      }
    }

    ready(value) {
      this.stage.classList.toggle("ready", value);
      this.stage.tabIndex = value ? 0 : -1;
      if (value) this.stage.setAttribute("aria-describedby", "spin-help");
      else this.stage.removeAttribute("aria-describedby");
      this.$(".poster").hidden = value;
      for (const selector of [".scene", ".tools", ".instructions"]) this.$(selector).hidden = !value;
    }

    updatePose(animate) {
      this.carton.classList.toggle("stepping", animate);
      this.carton.style.transform = `rotateX(${this.pitch}deg) rotateY(${this.yaw}deg)`;
    }

    goTo(view) {
      this.endDrag();
      const previous = this.yaw;
      if (view === "left" || view === "right") {
        this.yaw = (Math.round(previous / 90) + (view === "left" ? -1 : 1)) * 90;
      } else {
        const aim = view === "back" ? 180 : 0;
        this.yaw = aim + 360 * Math.round((previous - aim) / 360);
      }
      this.pitch = 0;
      this.updatePose(true);
      const side = ["Front", "Left spine", "Back", "Right spine"][((Math.round(this.yaw / 90) % 4) + 4) % 4];
      this.$(".sr").textContent = `${this.game.title}. ${side}.`;
    }

    startDrag(event) {
      if (!this.stage.classList.contains("ready") || !event.isPrimary || event.button !== 0) return;
      this.stage.setPointerCapture(event.pointerId);
      this.stage.focus({ preventScroll: true });
      this.stage.classList.add("dragging");
      this.carton.classList.remove("stepping");
      this.gesture = { id: event.pointerId, x: event.clientX, y: event.clientY,
        yaw: this.yaw, pitch: this.pitch, intent: event.pointerType === "touch" ? "pending" : "rotate" };
    }

    drag(event) {
      const g = this.gesture;
      if (!g || g.id !== event.pointerId) return;
      const dx = event.clientX - g.x, dy = event.clientY - g.y;
      if (g.intent === "pending") {
        if (Math.max(Math.abs(dx), Math.abs(dy)) < 8) return;
        g.intent = Math.abs(dx) >= Math.abs(dy) ? "rotate" : "scroll";
      }
      if (g.intent === "scroll") return;
      const degrees = 270 / this.stage.clientWidth;
      this.yaw = g.yaw + dx * degrees;
      this.pitch = clampPitch(g.pitch - dy * degrees);
      this.updatePose(false);
    }

    endDrag() {
      const id = this.gesture?.id;
      this.gesture = null;
      this.stage?.classList.remove("dragging");
      if (id !== undefined && this.stage.hasPointerCapture(id)) this.stage.releasePointerCapture(id);
    }

    key(event) {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      switch (event.key) {
        case "ArrowLeft": this.yaw -= 15; break;
        case "ArrowRight": this.yaw += 15; break;
        case "ArrowUp": this.pitch = clampPitch(this.pitch - 15); break;
        case "ArrowDown": this.pitch = clampPitch(this.pitch + 15); break;
        case "Home": this.yaw = defaultYaw; this.pitch = defaultPitch; break;
        default: return;
      }
      event.preventDefault();
      this.updatePose(true);
    }
  }
  customElements.define(tag, ColorPagesShelf);
})();
