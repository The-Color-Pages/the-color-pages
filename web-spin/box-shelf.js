(() => {
  "use strict";

  const base = new URL(".", document.currentScript.src);
  // Carry the page's ?v= cache stamp to the stylesheet, so they update together.
  const stamp = new URL(document.currentScript.src).search;
  const tag = "color-pages-shelf";
  if (!window.customElements || customElements.get(tag)) return;
  const games = [
    { slug: "inkspring", title: "Inkspring", ink: "#ec008c",
      back: "Find the five-letter word before the sixth guess runs out. Mint marks a letter in the right place. Gold puts it elsewhere. String together scoring guesses and watch the keys heat up.",
      facts: ["Daily Puzzle — All four profiles share one word for the day.", "Marathon — Keep solving to raise your score multiplier."] },
    { slug: "prism-sudoku", title: "Prism Sudoku", ink: "#00aeef",
      back: "Fill every row, column and outlined three-by-three box with all nine pieces. Play by color, switch to digits, or read the board in black-and-white symbols. The same puzzle works all three ways.",
      facts: ["128 puzzles — Pick a puzzle from Dawn, Tide, Ember or Nova.", "Time Attack — Race your best time or a friend over a link cable."] },
    { slug: "honey-tilt", title: "Honey Tilt", ink: "#ffe600",
      back: "Light a letter, then hit its bumper to add it to your word. The gold center letter belongs in every answer. When you have at least four letters, shoot the red BANK cup to score.",
      facts: ["Eight hives — Bank eight different words in a hive to earn its medal.", "Pangram — Use all seven letters for a seven-point bonus."] },
    { slug: "cypher-grid-zero", title: "Cypher Grid Zero", ink: "#161616",
      back: "You’re a Signal Corps scout. Read the clues, get behind a letter stone and push it into the grid. A crossing serves two words. Lock the last entry into place while the sentry looks away.",
      facts: ["Field Intel — Pause the patrols to read the clues and check crossings.", "Service hatches — Take a tunnel to reach the far side of a stone."] },
    // The Special Features line shares the shelf. Its box files live with its section.
    { slug: "excitebird", title: "Excitebird", ink: "#2e3192", line: "Special Features", dir: "../special-features/assets",
      back: "Carry speed into the loop and ride the inside rail. Launch from a ramp, tuck into a flip and line up both wheels with the landing. Lose the bike and you’re on foot until you reach another.",
      facts: ["Stage Tour — Land four flips in Kestrel Quarry and ride five loops on Velvet Circuit.", "Wing token — Catch a wing to glide. Each tap of A gives you another wingbeat."] },
    { slug: "lefty-taxi", title: "Lefty Taxi", ink: "#f7941d", line: "Special Features", dir: "../special-features/assets",
      editions: [{ id: "blue-rx", name: "Blue RX", folder: "lefty-taxi-blue-rx" },
                 { id: "red", name: "Original red", folder: "lefty-taxi" }],
      back: "Kit is waving outside the record shop. Hold the throttle to go straight, then lift at the junction for the diner. Drop Kit at the checkered flag and follow dispatch to the next fare.",
      facts: ["On the meter — Clock in for 75 seconds. Every delivery buys you more time.", "Close call — Slip past oncoming traffic for a three-dollar bonus."] },
    { slug: "air-and-fir", title: "Air & Fir", ink: "#244D41", line: "Special Features", dir: "../special-features/assets",
      back: "Leave the city at nine, follow the Hudson to the nursery and bring a tree home for the Christmas portrait. The photographer loses the light at 16:20.",
      facts: ["At the nursery — Arrive early for the widest choice of trees.", "On the return — Ease off in the bends to steady the crown."] },
    { slug: "column-inches", title: "Column Inches", ink: "#146e75", line: "Works in Progress", platform: "Game Boy Color",
      back: "Miso won by a single vote. Can you fit his victory speech on page one? Draw a rectangle around each number. A six needs six squares. Fill the page and read the news.",
      facts: ["12 pages — Start with 30 squares. Work your way up to 63.", "117 stories — Open the archive to read yesterday’s paper."] },
    { slug: "out-of-sequence", title: "Out of Sequence", ink: "#ef502a", line: "Works in Progress", platform: "Game Boy Color",
      back: "Kit promises clear skies. One panel later she’s soaked. Sort the pictures into a Sunday strip and a daily, then work out when the watering can tipped.",
      facts: ["Visiting Hours — Join the stairs before a lost mitten misses its train.", "The Late Show — Time Hattie’s tap shoes to a silent film."] },
    { slug: "compositor", title: "The Compositor", ink: "#ffb729", line: "Works in Progress", platform: "Playdate",
      back: "The harbor beacon shines again after six dark days. The editor wants the engraving on the left, the ad at the bottom and the weather above the story. Where does the headline go?",
      facts: ["At the desk — Fit the pieces into sixteen spaces. Each Sunday brings three new notes from the editor.", "At the press — Turn the crank once to print. Read the dispatch and keep the first layout in your collection."] },
    { slug: "stationary", title: "Stationary", ink: "#ffb729", line: "Works in Progress", platform: "Playdate",
      back: "Joe Fox wants to buy the bookshop. The owner won’t sell. Now he wants to give her a bouquet of perfectly sharpened pencils. Every time a point snaps, another block of the Village is at risk.",
      facts: ["At the sharpener — Turn the crank to pare the wood. Stop when the pointer enters the striped band.", "At the counter — Press A to check the point. For a fresh pencil, press B at the desk."] }
  ];
  const faces = [
    ["front", "front"], ["back", "back"], ["side left", "spine-left"],
    ["side right", "spine-right"], ["end top", "top"], ["end bottom", "bottom"]
  ];
  const imageURL = (game, face, edition) =>
    new URL(`${game.dir || "assets"}/${edition?.folder || game.slug}/${face}.webp`, base).href;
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
      // line="Special Features" shows one line's boxes only; without it the shelf holds every box.
      const only = this.getAttribute("line");
      this.games = only ? games.filter(game => (game.line || "Weekend Edition") === only) : games;
      const heading = this.getAttribute("heading") || "The Box Shelf";
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <link rel="stylesheet">
        <slot></slot>
        <section class="shelf" aria-labelledby="shelf-heading" hidden>
          <div class="catalog">
            <h2 id="shelf-heading"></h2>
            <p class="intro">Choose a game to explore its box.</p>
            <div class="games" role="group" aria-label="Choose a game"></div>
            <label class="edition" hidden>Box edition <select></select></label>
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
      let line;
      $("#shelf-heading").textContent = heading;
      for (const game of this.games) {
        const group = game.line || "Weekend Edition";
        if (group !== line && !only) {
          line = group;
          const label = document.createElement("p");
          label.className = "line";
          label.textContent = group;
          $(".games").append(label);
        }
        const button = document.createElement("button");
        button.type = "button";
        button.className = "game";
        button.style.setProperty("--game-ink", game.ink);
        button.textContent = game.title;
        button.setAttribute("aria-label", [game.title, game.platform].filter(Boolean).join(", "));
        button.addEventListener("click", () => this.select(game));
        $(".games").append(button);
      }
      for (const button of root.querySelectorAll("[data-view]")) {
        button.addEventListener("click", () => this.goTo(button.dataset.view));
      }
      const editions = $(".edition select");
      editions.addEventListener("change", () => this.select(this.game, editions.value));
      this.stage.addEventListener("pointerdown", event => this.startDrag(event));
      this.stage.addEventListener("pointermove", event => this.drag(event));
      for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
        this.stage.addEventListener(event, () => this.endDrag());
      }
      this.stage.addEventListener("keydown", event => this.key(event));
      const query = new URLSearchParams(location.search);
      const first = this.games.find(game => game.slug === query.get("box")) || this.games[0];
      this.select(first, query.get("edition"));
    }

    activate() {
      this.observer?.disconnect();
      this.inView = true;
      this.loadFaces();
    }

    select(game, editionId) {
      const edition = game.editions?.find(item => item.id === editionId) || game.editions?.[0];
      if (game === this.game && edition === this.edition) return;
      this.endDrag();
      const picker = this.$(".edition select");
      if (this.game !== game) {
        picker.replaceChildren(...(game.editions || []).map(item => new Option(item.name, item.id)));
        this.$(".edition").hidden = !game.editions;
      }
      if (edition) picker.value = edition.id;
      this.edition = edition;
      this.game = game;
      this.stage.classList.toggle("landscape", game.platform === "Playdate");
      this.request = Symbol();
      this.yaw = defaultYaw;
      this.pitch = defaultPitch;
      this.updatePose(false);
      this.ready(false);
      const $ = this.$;
      const label = [game.title, edition?.name, game.platform, "box art"].filter(Boolean).join(" ");
      this.stage.setAttribute("aria-label", label);
      $(".poster").alt = label;
      $(".poster").src = imageURL(game, "poster", edition);
      $(".feedback").hidden = true;
      $(".sr").textContent = "";
      $(".description").textContent = game.back;
      $(".facts").replaceChildren(...game.facts.map(fact => {
        const li = document.createElement("li");
        li.textContent = fact;
        return li;
      }));
      this.shadowRoot.querySelectorAll("button.game").forEach((button, i) => {
        button.setAttribute("aria-pressed", String(this.games[i] === game));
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
            image.src = imageURL(game, file, this.edition);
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
