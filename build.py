#!/usr/bin/env python3
"""Build index.html from data/games.json and src/index.template.html.

Run `python3 build.py` after editing either file. `python3 build.py --check`
exits non-zero when index.html is out of date, without writing it.
"""
import datetime
import hashlib
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data" / "games.json"
TEMPLATE = ROOT / "src" / "index.template.html"
OUT = ROOT / "index.html"

NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
FRAME = {"c": "", "m": " frame-m", "y": " frame-y", "k": " frame-k", "o": " frame-o", "i": " frame-i"}
# Every game is released, in beta or in pre-release. Released and beta games can be played and downloaded.
STATUS = {"released": "Released", "beta": "Beta", "pre-release": "Pre-release"}


def status(game):
    if game["status"] not in STATUS:
        raise SystemExit(f"{game['slug']}: status must be one of {', '.join(STATUS)}, not {game['status']!r}")
    return game["status"]


def playable(game):
    return status(game) != "pre-release"


def version_of(*paths):
    """Short content hash, so a deploy never pairs new HTML with a cached old file."""
    h = hashlib.sha256()
    for path in paths:
        h.update((ROOT / path).read_bytes())
    return h.hexdigest()[:10]


def attr(text):
    return html.escape(str(text), quote=True)


def words(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def number(n):
    return NUMBERS[n] if n < len(NUMBERS) else str(n)


def downloads(game):
    """Return {"gbc": url|None, "pocket": url|None} for a game."""
    repo = game.get("repo")
    out = {}
    for kind in ("gbc", "pocket"):
        asset = (game.get("release_assets") or {}).get(kind)
        main = (game.get("main_assets") or {}).get(kind)
        if repo and asset and game.get("has_releases", True):
            out[kind] = f"https://github.com/gastevens/{repo}/releases/latest/download/{asset}"
        elif repo and main:
            out[kind] = f"https://github.com/gastevens/{repo}/raw/main/{main}"
        else:
            out[kind] = None
    return out


def byline(game):
    parts = ["From the Games Desk", "Game Boy Color"]
    if not playable(game):
        parts.append('<b class="stamp">Pre-release</b>')
    else:
        if status(game) == "beta":
            parts.append('<b class="stamp">Beta</b>')
        v = game["version"]
        parts.append(v if not v[0].isdigit() else f"Version {v}")
        parts.append(f"Released {long_date(game['released'])}")
    return " <span>·</span> ".join(parts)


def actions(game):
    links = downloads(game)

    def on(href, label, primary=False):
        cls = "btn" if primary else "btn btn-ghost"
        return f'<a class="{cls}" href="{attr(href)}">{label}</a>'

    def off(label):
        return f'<span class="btn btn-off">{label}</span>'

    row = [
        on(game["play"], "Play in your browser", True) if game.get("play") else off("Play coming"),
        on(links["gbc"], ".gbc") if links["gbc"] else off(".gbc coming"),
        on(links["pocket"], ".pocket") if links["pocket"] else off(".pocket coming"),
        on(game["guide"], "Guide") if game.get("guide") else off("Guide coming"),
    ]
    return "\n".join("            " + r for r in row)


def img(f, cls=None, lazy=True):
    cls = cls or ("art" if f.get("smooth") else "px")
    loading = ' loading="lazy"' if lazy else ""
    return (f'<img class="{cls}" src="{attr(f["src"])}" width="{f["width"]}" height="{f["height"]}" '
            f'alt="{attr(f["alt"])}"{loading}>')


def line_mark(game):
    """The Special Features banner, printed on that line's boxes, goes over its stories and cards too."""
    return '<span class="kicker k-k line-sf">Special Features</span>' if game.get("line") == "special" else ""


def story(game, plate_no):
    ink = game["ink"]
    copy = "\n".join(
        f'            <p{" class=\"dropcap\"" if i == 0 else ""}>{p}</p>' for i, p in enumerate(game["copy"]))
    keys = "\n".join(
        f'              <li><span class="tile t-{tone}">{mark}</span><span>{text}</span></li>'
        for mark, tone, text in game["keybox"]["rows"])
    p, f = game["plate"], game["figure"]
    return f'''      <!-- {game["page"]} {game["title"].upper()} -->
      <section class="story-row sec-{ink}" id="{game["slug"]}" aria-labelledby="{game["slug"]}-hed">
        <figure class="plate">
          <div class="plate-frame{FRAME[ink]}">
            {img(p)}
          </div>
          <figcaption><span class="cap-label">Plate {plate_no}.</span> {p["caption"]} <span class="credit">{p["credit"]}</span></figcaption>
        </figure>

        <article class="story">
          <p class="story-top"><span class="kickers">{line_mark(game)}<span class="kicker k-{ink}">{game["section"]}</span></span><span class="folio">Page {game["page"]}</span></p>
          <h2 class="hed hed-lg" id="{game["slug"]}-hed">{game["headline"]}</h2>
          <p class="deck">{game["deck"]}</p>
          <p class="byline">{byline(game)}</p>
          <div class="copy cols-2">
{copy}
          </div>
          <p class="actions">
{actions(game)}
          </p>
        </article>

        <aside class="briefs" aria-label="{attr(game["title"])} at a glance">
          <figure>
            {img(f)}
            <figcaption>{f["caption"]}</figcaption>
          </figure>
          <div class="clue-key">
            <h3>{game["keybox"]["title"]}</h3>
            <ul>
{keys}
            </ul>
          </div>
        </aside>
      </section>'''


def card(game):
    ink = game["ink"]
    href = game["play"] if playable(game) and game.get("play") else f"#{game['slug']}"
    pill = {"released": '<span class="pill">Play</span>',
            "beta": '<span class="pill">Play the beta</span>',
            "pre-release": '<span class="pill pill-soon">Pre-release</span>'}[status(game)]
    return f'''          <a class="game-card card-{ink}" href="{attr(href)}">
            <span class="card-art" aria-hidden="true">
              {game["card"]["art"]}
            </span>
            <span class="card-body">
              <span class="card-folio">{game["page"]} · {game["section"]}</span>
              <strong>{game["title"]}</strong>
              <span>{game["card"]["blurb"]}</span>
              {pill}
            </span>
          </a>'''


def box_score(game):
    b = game["box_score"]
    if not playable(game):
        version, released = "In development", "Not yet"
    else:
        version = game["version"]
        released = long_date(game["released"])
    rows = [("Status", STATUS[status(game)]), ("Version", version), ("Released", released)]
    rows += [(k, b[k]) for k in ("Modes", "Link cable", "Save", "Cartridge", "Platforms")]
    rows += [tuple(r) for r in b.get("more", [])]
    body = "\n".join(f'              <tr><th scope="row">{k}</th><td>{v}</td></tr>' for k, v in rows)
    return f'''          <table class="score-{game["ink"]}">
            <caption><span class="folio">{game["page"]}</span> {game["title"]}</caption>
            <tbody>
{body}
            </tbody>
          </table>'''


def feature(data, by_slug):
    f = data["feature"]
    game = by_slug[f["game"]]
    minis = []
    for item in f["items"]:
        minis.append(f'''          <article class="mini">
            {img(item)}
            <p class="kicker k-{item["ink"]}">{item["kicker"]}</p>
            <h3 class="hed hed-sm">{item["headline"]}</h3>
            <p>{item["text"]}</p>
          </article>''')
    s = f["sidebar"]
    text = "\n".join(f"            <p>{t}</p>" for t in s["text"])
    figs = "\n".join(f'''          <figure class="access-fig">
            {img(x)}
            <figcaption>{x["caption"]}</figcaption>
          </figure>''' for x in s["figures"])
    return f'''      <!-- {f["page"]} WEEKEND FEATURE -->
      <section class="supplement" id="feature">
        <header class="section-head">
          <p class="section-label">{f["label"]} <span class="folio">Page {f["page"]}</span></p>
          <p class="feature-game">This week: <a href="#{game["slug"]}">{game["title"]}</a></p>
          <h2 class="hed hed-lg">{f["headline"]}</h2>
          <p class="deck">{f["deck"]}</p>
        </header>
        <div class="trio">
{chr(10).join(minis)}
        </div>

        <div class="feature-row">
          <article class="access" id="access">
            <p class="kicker k-k">{s["kicker"]}</p>
            <h3 class="hed hed-md">{s["headline"]}</h3>
{text}
          </article>
{figs}
        </div>
      </section>'''


def build():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    games = data["games"]
    by_slug = {g["slug"]: g for g in games}
    released = [g for g in games if playable(g)]
    coming = [g for g in games if not playable(g)]
    beta = [g["title"] for g in games if status(g) == "beta"]

    index = [(g["slug"], g["index_line"], g["page"]) for g in games]
    f = data["feature"]
    index += [("feature", f["index_line"], f["page"]), ("access", f["sidebar"]["index_line"], f["sidebar"]["page"]),
              ("scores", "The box score", "C1"), ("box-shelf", "Every box, ready to turn over", "C2"),
              ("special-features", "Special Features on the shelf", "C3"), ("load", "Loading a cartridge", "D1")]

    def link_list(pairs):
        return " · ".join(f'<a href="{attr(u)}">{t}</a>' for t, u in pairs if u)

    no_pocket = [g["title"] for g in released if not downloads(g)["pocket"]]
    pocket_missing = ""
    if no_pocket:
        verb = "doesn’t" if len(no_pocket) == 1 else "don’t"
        noun = "a Pocket build" if len(no_pocket) == 1 else "Pocket builds"
        pocket_missing = f" {words(no_pocket)} {verb} have {noun} yet."

    titles = [g["title"] for g in released]
    colophon = (f"{number(len(released)).capitalize()} games are free to play now: "
                + words(f'<a href="https://github.com/gastevens/{g["repo"]}">{g["title"]}</a>' for g in released) + ".")
    if beta:
        colophon += f" {words(beta)} {'is' if len(beta) == 1 else 'are'} in beta."
    if coming:
        colophon += f" {words(g['title'] for g in coming)} {'is' if len(coming) == 1 else 'are'} in pre-release."

    meta = (f"The weekend games section, in full color. {words(titles)} are free games for Game Boy Color, "
            f"ModRetro Chromatic and Analogue Pocket. Play in your browser or download the ROMs.")
    if coming:
        meta += f" {words(g['title'] for g in coming)} {'is' if len(coming) == 1 else 'are'} on the way."
    og = "The weekend games section, in full color: " + words(
        f"{g['section'].lower()}" for g in games) + ", for Game Boy Color."

    values = {
        "meta_description": attr(meta),
        "og_description": attr(og),
        # The share image shows the main shelf's boxes only.
        "all_titles": attr(", ".join(g["title"] for g in games if g.get("line") != "special")),
        "nav": "\n".join(f'        <a href="#{g["slug"]}">{g["section"]}</a>' for g in games),
        "cards": "\n\n".join(card(g) for g in games),
        "index": "\n".join(f'            <li><a href="#{s}">{t}</a><span>{p}</span></li>' for s, t, p in index),
        "stories": "\n\n".join(story(g, i + 1) for i, g in enumerate(games)),
        "feature": feature(data, by_slug),
        "box_score_hed": "Every Cartridge, by the Numbers",
        "box_scores": "\n".join(box_score(g) for g in games),
        "links_play": link_list((g["title"], g.get("play")) for g in released),
        "links_setup": link_list((f'{g["title"]} guide', g.get("setup_guide")) for g in released),
        "links_pocket": link_list((f'{g["title"]} .pocket', downloads(g)["pocket"]) for g in released),
        "pocket_missing": pocket_missing,
        "links_gbc": link_list((f'{g["title"]} .gbc', downloads(g)["gbc"]) for g in released),
        "colophon": colophon,
        "v_styles": version_of("styles.css"),
        "v_script": version_of("script.js"),
        "v_shelf": version_of("web-spin/box-shelf.js", "web-spin/box-shelf.css"),
        "v_special": version_of("special-features/box-shelf.js", "special-features/box-shelf.css"),
    }
    out = TEMPLATE.read_text(encoding="utf-8")
    for key, value in values.items():
        out = out.replace("{{" + key + "}}", value)
    if "{{" in out:
        raise SystemExit("Unfilled placeholder in template: " + out[out.index("{{"):out.index("{{") + 40])
    return out


if __name__ == "__main__":
    page = build()
    if "--check" in sys.argv:
        if OUT.read_text(encoding="utf-8") != page:
            sys.exit("index.html is out of date. Run python3 build.py.")
        print("index.html is up to date.")
    else:
        OUT.write_text(page, encoding="utf-8")
        print(f"Wrote {OUT.relative_to(ROOT)}")
