#!/usr/bin/env python3
"""Build the whole paper from data/ and src/.

  index.html                     the front page, from src/index.template.html
  games/<slug>/index.html        each game's own page (A1, A2, ...): full story, box score, release notes
  manuals/index.html             the Manuals section front
  manuals/<slug>/index.html      each game's manual (M1, M2, ...), from the online guide or print manuscript
  special-features/index.html    the Special Features section, with its box shelf
  box-scores/index.html          Box Scores (C2): every box score, with the 3D box and cartridge, emulator art and manuals
  cartridges/status.js           each cartridge's release status for the cartridge viewer
  features/index.html           every Weekend Feature, newest first
  features/<slug>/index.html     each Weekend Feature, from `feature.stories` and data/features/<slug>.html
  minis/index.html               the Minis section front (N), from `minis` in data/games.json
  minis/<slug>/index.html        a browser player for each mini, from src/mini.template.html
  minis/<slug>/gbstudio.json     that player's settings; the ROM beside it is checked in as game.gbc

Game listings come from data/games.json. Web guides live in data/manuals/, illustrated print
manuscripts in data/print-manuals/, and release notes in data/releases/.

Run `python3 build.py` after editing any of them. `python3 build.py --check` exits non-zero when a
generated page is out of date, without writing anything.
"""
import datetime
import hashlib
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data" / "games.json"
TEMPLATE = ROOT / "src" / "index.template.html"
PAGE_TEMPLATE = ROOT / "src" / "page.template.html"
COLOPHON_TEMPLATE = ROOT / "src" / "colophon.template.html"
MINI_TEMPLATE = ROOT / "src" / "mini.template.html"

NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
FRAME = {"c": "", "m": " frame-m", "y": " frame-y", "k": " frame-k", "o": " frame-o", "i": " frame-i", "g": " frame-g"}
# Only full releases get cards in Today's Games. Playable betas stay in Around Town.
STATUS = {"released": "Released", "beta": "Beta", "pre-release": "Pre-release", "coming-soon": "Coming soon"}


def status(game):
    if game["status"] not in STATUS:
        raise SystemExit(f"{game['slug']}: status must be one of {', '.join(STATUS)}, not {game['status']!r}")
    return game["status"]


def playable(game):
    return status(game) in ("released", "beta")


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
    """Use the named release for previews too. GitHub's /latest excludes prereleases."""
    release = latest_release(game) if playable(game) else latest_update(game)
    files = dict.fromkeys(("gbc", "pocket", "html"))
    if not release:
        for kind, path in (game.get("main_assets") or {}).items():
            if game.get("repo") and kind in files and path:
                files[kind] = f"{repo_url(game)}/raw/main/{path}"
        return files
    for kind in files:
        candidates = [name for name in release["assets"] if name.endswith("." + kind)]
        if kind == "html":
            names = [name for name in candidates if name.endswith("-play.html")]
        else:
            names = [name for name in candidates if name.endswith(f"-{release['tag']}.{kind}")]
        if not names and kind != "html":
            alias = game.get("release_assets", {}).get(kind)
            if alias in candidates:
                names = [alias]
            elif len(candidates) == 1:
                names = candidates
        files[kind] = (f'{repo_url(game)}/releases/download/{release["tag"]}/{names[0]}'
                       if len(names) == 1 else None)
    return files


def byline(game, system=True):
    """The metadata line. The front page leaves out the system: every game here is for Game Boy Color."""
    parts = ["From the Games Desk"] + (["Game Boy Color"] if system else [])
    if not playable(game):
        parts.append('<b class="stamp">Pre-release</b>')
        if release := latest_update(game):
            parts.extend([update_label(release), long_date(release["date"])])
    else:
        if status(game) == "beta":
            parts.append('<b class="stamp">Beta</b>')
        v = game["version"]
        parts.append(v if not v[0].isdigit() else f"Version {v}")
        parts.append(f"Released {long_date(game['released'])}")
    return " <span>·</span> ".join(parts)


def game_url(game, root=""):
    return f"{root}games/{game['slug']}/"


def manual_url(game, root=""):
    return f"{root}manuals/{game['slug']}/"


def manual_page_no(game):
    """A game's manual takes its page number into the M section: A3 becomes M3."""
    return "M" + game["page"][1:]


def manual_source(game):
    slug = game["slug"]
    for path in (ROOT / "data" / "manuals" / f"{slug}.html", ROOT / "data" / "print-manuals" / f"{slug}.json"):
        if path.is_file():
            return path
    return None


def has_manual(game):
    return manual_source(game) is not None


def manual_pdf_link(game, root="", css=""):
    path = game.get("manual_pdf")
    if not path:
        return ""
    if not (ROOT / path).is_file():
        raise FileNotFoundError(f"{game['title']} print manual is missing: {path}")
    style = f' class="{css}"' if css else ""
    edition = f' · {attr(game["manual_edition"])}' if game.get("manual_edition") else ""
    return (f'<a{style} href="{attr(root + path)}" download aria-label="Download the '
            f'{attr(game["title"])} print manual (PDF){edition}">Download print manual (PDF){edition}</a>')


def actions(game, root="", manual=True, gateway=False):
    """The button row. On a game page (`gateway`) it also carries the release notes and the GitHub repo:
    the game page is where a reader plays, downloads and follows a game."""
    links = downloads(game)

    def on(href, label, primary=False):
        cls = "btn" if primary else "btn btn-ghost"
        return f'<a class="{cls}" href="{attr(href)}">{label}</a>'

    def off(label):
        return f'<span class="btn btn-off">{label}</span>'

    if game.get("play"):
        label = "Play the beta" if status(game) == "pre-release" else "Play in your browser"
        browser = on(game["play"], label, True)
    elif links["html"]:
        browser = on(links["html"], "Download browser file", True)
    else:
        browser = off("Play coming")
    row = [
        browser,
        on(links["gbc"], ".gbc") if links["gbc"] else off(".gbc coming"),
        on(links["pocket"], ".pocket") if links["pocket"] else off(".pocket coming"),
    ]
    if manual:
        row.append(on(manual_url(game, root), f"Manual <span class=\"folio-in\">{manual_page_no(game)}</span>")
                   if has_manual(game) else off("Manual coming"))
    if gateway:
        row.append(on("#changelog", "Release notes") if releases_of(game) else off("Release notes coming"))
        row.append(on(repo_url(game), "GitHub") if game.get("repo") else off("GitHub coming"))
    return "\n".join("            " + r for r in row)


def thumb(src, width):
    """The smaller copy of a local picture that tools/make_thumbs.py writes beside it
    (`cover-art.jpg` -> `cover-art.800.webp`), or the picture itself when there's none."""
    if "://" in src or "?" in src:
        return src
    small = (ROOT / src).with_name(f"{pathlib.PurePath(src).stem}.{width}.webp")
    return str(small.relative_to(ROOT)) if small.exists() else src


def lazy_images(markup):
    """Synced release notes and manuals carry GitHub's own <img> tags; they load as they scroll in."""
    return re.sub(r"<img(?![^>]*\sloading=)", '<img loading="lazy" decoding="async"', markup)


def img(f, cls=None, lazy=True, root="", small=None):
    """A picture. `small` asks for the thumbnail of that width, for smooth art shown at a column's
    width; pixel art always prints from its original so no pixel is resampled."""
    cls = cls or ("art" if f.get("smooth") else "px")
    loading = ' loading="lazy"' if lazy else ""
    src = thumb(f["src"], small) if small and f.get("smooth") else f["src"]
    return (f'<img class="{cls}" src="{attr(root + src)}" width="{f["width"]}" height="{f["height"]}" '
            f'alt="{attr(f["alt"])}"{loading} decoding="async">')


def pairs_with_plate(game):
    """A second gameplay capture shares the plate's frame, split down the middle, instead of
    running as its own picture. Cover art and other smooth art keep their own slot."""
    f = game["figure"]
    return not f.get("smooth") and f["src"] != game["plate"]["src"]


ANIMATED = (".gif", ".mp4", ".webm")


def is_clip(f):
    return f["src"].lower().endswith(ANIMATED)


def pane_figure(game):
    """The right-hand pane. Greg, 2026-12-08: two clips never run side by side, since nobody can
    follow both at once, unless they show the same thing before and after a change
    (`"before_after": true` on the figure). Otherwise the second pane prints its `still`."""
    p, f = game["plate"], game["figure"]
    if not (is_clip(p) and is_clip(f)) or f.get("before_after"):
        return f
    if "still" not in f:
        raise SystemExit(f"{game['slug']}: the plate and figure are both clips. Give the figure a "
                         f"`still` (a frame as PNG) or mark it `before_after`.")
    return {**f, **f["still"]}


def plate_figure(game, label, root=""):
    """The story's plate. With a second capture it is one frame cut in half, left and right,
    captioned pane by pane, the way a newspaper runs two pictures in one slot."""
    p, f = game["plate"], pane_figure(game)
    frame = f"plate-frame{FRAME[game['ink']]}"
    if not pairs_with_plate(game):
        return f'''<figure class="plate">
          <div class="{frame}">
            {img(p, root=root)}
          </div>
          <figcaption><span class="cap-label">{label}</span> {p["caption"]} <span class="credit">{p["credit"]}</span></figcaption>
        </figure>'''
    return f'''<figure class="plate">
          <div class="{frame}">
            <div class="split split-2">
              {img(p, root=root)}
              {img(f, root=root)}
            </div>
          </div>
          <figcaption class="cap-panes"><span class="cap-label">{label}</span> <b>Left:</b> {p["caption"]} <b>Right:</b> {f["caption"]} <span class="credit">{p["credit"]}</span></figcaption>
        </figure>'''


def line_mark(game):
    """The Special Features banner, printed on that line's boxes, goes over its stories and cards too."""
    return '<span class="kicker k-k line-sf">Special Features</span>' if game.get("line") == "special" else ""


def paragraphs(texts, indent="            "):
    return "\n".join(f'{indent}<p{" class=\"dropcap\"" if i == 0 else ""}>{p}</p>' for i, p in enumerate(texts))


def jump(game, root=""):
    return (f'<p class="jump"><a href="{game_url(game, root)}">Continued on {game["page"]}'
            f'<span class="visually-hidden">: {attr(game["title"])}</span></a></p>')


def latest_release(game):
    """The newest published, non-prerelease GitHub release, or None."""
    rel = [r for r in releases_of(game) if not r["prerelease"]] if game.get("repo") else []
    return rel[0] if rel else None


def latest_update(game):
    """The game's newest published release of any kind, betas and alphas included."""
    rel = releases_of(game) if game.get("repo") else []
    return rel[0] if rel else None


def news_art(game, update):
    """The pictures for a game's front-page story. Greg wants new graphics with every release
    (2026-12-08), so a `news` block in games.json carries captures from that build, keyed by its tag.
    Until a new release gets its own, the story falls back to the game's standing plate."""
    n = game.get("news")
    if n and n["tag"] == update["tag"]:
        return {**game, "plate": n["plate"], "figure": n["figure"]}
    return game


def update_label(r):
    """"Beta 2", "Version 3.4", "Alpha": a release's version as a reader would say it."""
    tag = r["tag"].lstrip("v.")
    m = re.match(r"(\d+(?:\.\d+)*)(?:-(alpha|beta)(?:\.(\d+(?:\.\d+)*))?)?$", tag)
    if not m:
        return r["tag"]
    num, stage, n = m.groups()
    if not stage:
        return f"Version {num}"
    return f"{stage.capitalize()} {n}" if n else stage.capitalize()


def news_byline(game, update):
    """A front story's metadata: the desk, the game's status if it isn't out yet, and the update's
    version and date. No system name: every game here is for Game Boy Color."""
    parts = ["From the Games Desk"]
    if status(game) != "released":
        parts.append(f'<b class="stamp">{STATUS[status(game)]}</b>')
    parts += [update_label(update), f"Released {long_date(update['date'])}"]
    return " <span>·</span> ".join(parts)


def first_sentence(item):
    """A notes item cut to its bold lead and the sentence after it, so the front page stays a digest."""
    m = re.match(r"(<strong>.*?</strong>\s*)?(.*?[.!?])(?=\s+[A-Z<]|\s*$)", item, re.S)
    return (m.group(1) or "") + m.group(2) if m else item


def release_news(game, update):
    """Print the opening line and first few items, then jump to the full notes on the game's page."""
    notes = re.sub(r"<table>.*?</table>|<img[^>]*>", "", update["notes"], flags=re.S)
    notes = re.sub(r"</?a\b[^>]*>", "", notes)  # links stay in the full notes on the game page
    first = re.search(r"<p>(.*?)</p>", notes, re.S)
    items = []
    for ul in re.findall(r"<ul>(.*?)</ul>", notes, re.S):
        items = [i.strip() for i in re.findall(r"<li>(.*?)</li>", ul, re.S)]
        if items:
            break
    out = ['            <p class="rel-label">From the release notes</p>']
    if first:
        out.append(f'            <p class="dropcap">{first.group(1).strip()}</p>')
    if items:
        lis = "\n".join(f"              <li>{first_sentence(i)}</li>" for i in items[:3])
        more = (f'\n              <li class="rel-more">{number(len(items) - 3).capitalize()} more '
                f'in the full notes.</li>') if len(items) > 3 else ""
        out.append(f'            <ul class="rel-items">\n{lis}{more}\n            </ul>')
    out.append(f'            <p class="jump"><a href="{game_url(game)}#changelog">Full release notes on {game["page"]}'
               f'<span class="visually-hidden">: {attr(game["title"])}</span></a></p>')
    return "\n".join(out)


def story(game, update, plate_no):
    """A full-width news row with a box card. The second row puts the picture on the right."""
    layout = "mirror" if plate_no == 2 else "lead"
    ink = game["ink"]
    game = news_art(game, update)
    top = f'''<p class="story-top"><span class="kickers">{line_mark(game)}<span class="kicker k-{ink}">{game["section"]}</span></span><a class="folio" href="{game_url(game)}">Page {game["page"]}</a></p>'''
    plate = plate_figure(game, f"Plate {plate_no}.")
    article = f'''<article class="story">
          {top}
          <h2 class="hed hed-lg" id="{game["slug"]}-hed"><a href="{game_url(game)}">{game["headline"]}</a></h2>
          <p class="deck">{game["deck"]}</p>
          <p class="byline">{news_byline(game, update)}</p>
          <div class="copy cols-2">
{release_news(game, update)}
          </div>
        </article>'''
    first, second = (plate, article) if layout == "lead" else (article, plate)
    return f'''      <!-- {game["page"]} {game["title"].upper()} -->
      <section class="story-row story-{layout} sec-{ink}" id="{game["slug"]}" aria-labelledby="{game["slug"]}-hed">
        {first}

        {second}

{box_card(game)}
      </section>'''


def first_release(game):
    """The date a game first came out: its oldest GitHub release, else its listed release date."""
    rel = [r for r in releases_of(game) if not r["prerelease"]] if game.get("repo") else []
    return min(r["date"] for r in rel) if rel else game.get("released")


def box_card(game):
    """A front story's sidebar: the game's 3D box, cut out of its render, with the name, the tagline
    from the box, when it first came out, and links to its page, its repository and its player.
    Greg asked for these three links here (2026-12-04), the one exception to the front's no-buttons rule."""
    slug_dir = game["cover"]["src"].split("/")[1]
    box3d = ROOT / "assets" / slug_dir / "box-3d.webp"
    if box3d.exists():
        small = thumb(f"assets/{slug_dir}/box-3d.webp", 300)
        art = (f'<img class="art" src="{small}?v={version_of(small)}" '
               f'width="600" height="816" alt="{attr(game["title"])} box art" loading="lazy">')
    else:
        art = f'<img class="art flat" src="{art_png(game, "box")}" width="576" height="732" alt="{attr(game["title"])} box art" loading="lazy">'
    first = first_release(game)
    links = [f'<a href="{game_url(game)}">Game page<span class="visually-hidden">: {attr(game["title"])}</span></a>']
    if game.get("repo"):
        links.append(f'<a href="{repo_url(game)}">GitHub</a>')
    if game.get("play"):
        label = "Play the beta" if status(game) == "pre-release" else "Play in browser"
        links.append(f'<a href="{attr(game["play"])}">{label}</a>')
    when = f'First released {long_date(first)}' if first and playable(game) else STATUS[status(game)]
    return f'''        <aside class="briefs box-card" aria-label="{attr(game["title"])} at a glance">
          <a class="box-card-art" href="{game_url(game)}" tabindex="-1">{art}</a>
          <h3 class="box-card-name"><a href="{game_url(game)}">{game["title"]}</a></h3>
{f'          <p class="box-card-tag">{game["tagline"]}</p>{chr(10)}' if game.get("tagline") else ""}          <p class="box-card-date">{when}</p>
          <ul class="box-card-links">
{chr(10).join(f"            <li>{l}</li>" for l in links)}
          </ul>
        </aside>'''


def front_stories(games):
    """Three most recent updates, one per game. Same-day releases keep the paper's game order."""
    news = [(g, update) for g in games if (update := latest_update(g))]
    news.sort(key=lambda item: item[1]["date"], reverse=True)
    slugs = [g["slug"] for g, _ in news]
    assert len(slugs) == len(set(slugs)), "a game can only have one story on the front"
    return [story(g, update, i) for i, (g, update) in enumerate(news[:3], 1)]


def card(game):
    ink = game["ink"]
    href = game.get("play") or game_url(game)
    return f'''          <a class="game-card card-{ink}" href="{attr(href)}">
            <span class="card-art" aria-hidden="true">
              {game["card"]["art"]}
            </span>
            <span class="card-body">
              <span class="card-folio">{game["page"]} · {game["section"]}</span>
              <strong>{game["title"]}</strong>
              <span>{game["card"]["blurb"]}</span>
              <span class="pill">Play</span>
            </span>
          </a>'''


def box_score(game):
    b = game["box_score"]
    if not playable(game):
        update = latest_update(game)
        rows = ([("Public build", update_label(update)), ("Published", long_date(update["date"]))]
                if update else [("Version", "In development"), ("Released", "Not yet")])
    else:
        # The front's box cards give the first release, so a game with a later one shows both here.
        first, latest = first_release(game), game["released"]
        rows = [("Version", game["version"])]
        if first and first != latest:
            rows += [("First released", long_date(first)), ("Latest release", long_date(latest))]
        else:
            rows += [("Released", long_date(latest))]
    rows = [("Status", STATUS[status(game)])] + rows
    rows += [(k, b[k]) for k in ("Modes", "Link cable", "Save", "Cartridge", "Platforms")]
    rows += [tuple(r) for r in b.get("more", [])]
    body = "\n".join(f'              <tr><th scope="row">{k}</th><td>{v}</td></tr>' for k, v in rows)
    return f'''          <table class="score-{game["ink"]}">
            <caption><span class="folio">{game["page"]}</span> {game["title"]}</caption>
            <tbody>
{body}
            </tbody>
          </table>'''


FEATURES = ROOT / "data" / "features"


def feature_body(f, root=""):
    """The Weekend Feature's article, from data/features/<slug>.html. `{root}` in it is the path back to the site root."""
    body = (FEATURES / f"{f['slug']}.html").read_text(encoding="utf-8").replace("{root}", root)
    return body.replace("<p>", '<p class="dropcap">', 1)


def latest_story(data):
    """The newest story, with the section's page, label and sidebar. B1 shows it when script is off."""
    f = data["feature"]
    story = max(f["stories"], key=lambda x: x["date"])
    return {**story, "page": f["page"], "label": f["label"], "sidebar": f["sidebar"]}


def feature_url(f, root=""):
    return f"{root}features/{f['slug']}/"


def pitch_box_link(pitch, root=""):
    slug = pitch.get("box_slug")
    if not slug or not box_dir({"slug": slug}):
        return ""
    return (f'<a class="work-box" href="{root}?box={attr(slug)}#shelf">'
            f'Take the box down<span class="visually-hidden"> for {attr(pitch["label"])}</span></a>')


def feature_subject(f, by_slug, root=""):
    """Development stories can have packaging before they have a game page."""
    if "pitch" in f:
        pitch = f["pitch"]
        subject = f'{attr(pitch["label"])} · In development for {attr(pitch["platform"])}'
        link = pitch_box_link(pitch, root)
        return pitch["ink"], subject + (f' · {link}' if link else "")
    game = by_slug[f["game"]]
    return game["ink"], f'<a href="{game_url(game, root)}">{game["title"]}</a>'


def feature_story(f, by_slug, shown):
    """B1 normally uses the same illustration as the archive. A seasonal poster can replace the excerpt."""
    body = feature_body(f)
    hero = f["hero"]
    art = pathlib.PurePosixPath(hero["src"])
    if (art.parent != pathlib.PurePosixPath("assets/features") / f["slug"]
            or not hero.get("smooth") or is_clip(hero) or not (ROOT / art).is_file()
            or not re.search(rf'<img\b[^>]*\ssrc\s*=\s*["\']{re.escape(str(art))}["\']', body)):
        raise SystemExit(f'{f["slug"]}: use an illustration in assets/features/{f["slug"]}/ that appears in the article')
    ink, subject = feature_subject(f, by_slug)
    pin = f' data-pin-until="{attr(f["pin_until"])}"' if f.get("pin_until") else ""
    attrs = f'data-feature="{f["slug"]}" data-index="{attr(html.unescape(f["index_line"]))}"{pin}{"" if shown else " hidden"}'
    label = f'{f["label"]} <span class="folio">Page {f["page"]}</span>'
    if f.get("poster_headline"):
        return f'''        <div class="feature-story feature-poster" {attrs}>
          <a class="section-label" href="{feature_url(f)}">{label}<span class="visually-hidden"> — {f["headline"]}</span></a>
          <h2><a href="{feature_url(f)}">{f["poster_headline"]}</a></h2>
        </div>'''

    lede = re.findall(r"<p\b[^>]*>.*?</p>", body, re.S)[:f.get("lede", 1)]
    return f'''        <div class="feature-story" {attrs}>
          <header class="section-head">
            <p class="section-label">{label}</p>
            <p class="feature-game">This week: {subject}</p>
            <h2 class="hed hed-lg"><a href="{feature_url(f)}">{f["headline"]}</a></h2>
            <p class="deck">{f["deck"]}</p>
          </header>
          <div class="feature-lead sec-{ink}">
            <figure class="feature-fig" style="--ar:{hero["width"] / hero["height"]:.3f}">
              {img(hero, small=800)}
              <figcaption>{hero["caption"]}</figcaption>
            </figure>
            <div class="copy">
              {(chr(10) + "              ").join(lede)}
              <p class="jump"><a href="{feature_url(f)}">Continued in the Weekend Feature<span class="visually-hidden">: {attr(re.sub(r"<[^>]+>|&nbsp;", " ", f["headline"]))}</span></a></p>
              <p class="fa-more"><a href="features/">All the Weekend Features</a></p>
            </div>
          </div>
        </div>'''


def feature(data, by_slug):
    """B1 and the accessibility note on the front, as (feature, accessibility). All stories are printed
    so script.js can show the pinned story or pick one at random. Without script the latest one shows. The
    footer describes display options across all games."""
    f = latest_story(data)
    sec = data["feature"]
    stories = "\n".join(
        feature_story({**x, "page": sec["page"], "label": sec["label"]}, by_slug, x["slug"] == f["slug"])
        for x in sorted(sec["stories"], key=lambda x: x["date"], reverse=True))
    s = f["sidebar"]
    access_copy = "\n".join(f"        <p>{line}</p>" for line in s["text"])
    return f'''      <!-- {f["page"]} WEEKEND FEATURE with the Minis column beside it -->
      <section class="supplement feature-sec" id="feature">
        <div class="feature-main">
{stories}
        </div>
{minis_column(data["minis"])}
      </section>''', f'''      <section class="foot-access" id="access" aria-labelledby="access-hed">
        <h2 class="foot-access-hed" id="access-hed">{s["kicker"]}: {s["headline"]}</h2>
{access_copy}
      </section>'''


def minis_column(m, root=""):
    """The Minis column beside the Weekend Feature: one tile per mini, each a button into its player,
    and a last tile for the section front. The icons sit on their own paper, so each is framed as a tile."""
    tiles = "\n".join(f'''            <li><a class="mini-tile sec-{x["ink"]}" href="{root}minis/{x["slug"]}/">
              <img src="{root}assets/minis/icons/{x["slug"]}-192.webp" width="192" height="192" alt="" loading="lazy">
              <span>{x["title"]}</span>
            </a></li>''' for x in m["items"])
    return f'''        <aside class="minis-col" aria-labelledby="minis-col-hed">
          <p class="section-label">The Minis <span class="folio">Section N</span></p>
          <h3 class="minis-col-hed" id="minis-col-hed">Play a round</h3>
          <ul class="mini-tiles">
{tiles}
            <li><a class="mini-tile mini-tile-all" href="{root}minis/">
              <b aria-hidden="true">N</b>
              <span>All the minis</span>
            </a></li>
          </ul>
        </aside>'''


def feature_page(data, games, story):
    """features/<slug>/: the whole Weekend Feature, one readable column with its figures and clips."""
    f = {**story, "page": data["feature"]["page"], "label": data["feature"]["label"]}
    root = "../../"
    by_slug = {g["slug"]: g for g in games}
    ink, subject = feature_subject(f, by_slug, root)
    if "pitch" in f:
        next_link = f'<a class="turn-next" href="{root}#works-in-progress">More works in progress</a>'
    else:
        game = by_slug[f["game"]]
        next_link = f'<a class="turn-next" href="{game_url(game, root)}">{game["title"]} <span class="folio">{game["page"]}</span></a>'
        subject = "About " + subject
    plain = re.sub(r"<[^>]+>|&nbsp;", " ", f["headline"])
    main = f'''      <article class="feature-article sec-{ink}" aria-labelledby="hed">
        <header class="feature-head">
          <p class="story-top"><span class="kickers"><span class="kicker k-{ink}">{f["kicker"]}</span></span><span class="folio">{f["label"]} · Page {f["page"]}</span></p>
          <h1 class="hed hed-xl" id="hed">{f["headline"]}</h1>
          <p class="deck">{f["deck"]}</p>
          <p class="byline">{f["byline"]}<span>·</span>{subject}</p>
        </header>
        <div class="feature-body copy">
{feature_body(f, root)}
        </div>
      </article>

      <nav class="turn" aria-label="Turn the page">
        <a class="turn-prev" href="{root}features/">All the Weekend Features</a>
        {next_link}
      </nav>'''
    # Story-specific puzzles and diagrams load only with their article.
    assets = f'assets/features/{f["slug"]}/article'
    stylesheet = assets + ".css" if (ROOT / (assets + ".css")).is_file() else None
    script = assets + ".js"
    scripts = (f'  <script src="{root}{script}?v={version_of(script)}" defer></script>'
               if (ROOT / script).is_file() else "")
    return page(games, root, feature_url(f), html.unescape(plain), html.unescape(re.sub(r"<[^>]+>", "", f["deck"])),
                f'Section B <span>·</span> Page {f["page"]}', main, share_art=f["hero"],
                stylesheet=stylesheet, scripts=scripts)


# The box shelf (C3). A game joins it as soon as its box faces exist: front.webp and spine-left.webp
# at least, plus back, spine-right, top and bottom when they're there (a missing face prints in the
# game's ink). They're looked for in these folders, in order; {repo} is the repo name without "your-".
BOX_DIRS = ("assets/{slug}/box", "web-spin/assets/{slug}", "web-spin/assets/{repo}", "special-features/assets/{slug}")
BOX_FACES = (("front", "f-front"), ("back", "f-back"), ("spine-left", "f-left"),
             ("spine-right", "f-right"), ("top", "f-top"), ("bottom", "f-bottom"))
INK_HEX = {"c": "#00aeef", "m": "#ec008c", "y": "#ffe600", "k": "#161616", "o": "#f7941d", "i": "#2e3192", "g": "#244d41"}


def box_dir(game):
    repo = (game.get("repo") or game["slug"]).removeprefix("your-")
    for d in BOX_DIRS:
        d = d.format(slug=game.get("box_slug", game["slug"]), repo=repo)
        if (ROOT / d / "front.webp").exists() and (ROOT / d / "spine-left.webp").exists():
            return d
    return None


def box_face(d, name, cls):
    """One printed panel. CSS adds the folds and a halftone screen on the illustration."""
    if not (ROOT / d / f"{name}.webp").exists():
        return f'<span class="face {cls}"></span>'
    lazy = "" if name == "spine-left" else ' loading="lazy"'
    # On the shelf only a sliver of the front and back shows, so they print from a 96px copy;
    # script.js swaps in the full face when the box is taken down.
    full, src = f"{d}/{name}.webp", thumb(f"{d}/{name}.webp", 96)
    swap = f' data-full="{full}"' if src != full else ""
    return f'<span class="face {cls}"><img src="{src}"{swap} alt=""{lazy}></span>'


def cartridge_status(games):
    """cartridges/status.js: each cartridge's release status, so the viewer shows the clear shell and
    board only for released games. Keyed by cartridge slug, as in cartridges/catalog.js."""
    carts = [g for g in development_boxes() if cartridge_of(g)]
    status = {g.get("cartridge_slug", g["slug"]): g.get("status", "released") for g in [*games, *carts]}
    return ("// Generated by build.py from data/games.json. Do not edit.\n"
            f"window.cartridgeStatus = {json.dumps(status, indent=2)};\n")


def development_art(game, root=""):
    png = f'assets/{game["slug"]}/box-art.png'
    if not (ROOT / png).is_file():
        return ""
    return f'<a href="{root}{png}" download="{attr(game["title"])} box art.png">Box art (PNG)</a>'


def shelf_caption(game, directory):
    slug, title = game["slug"], game["title"]
    art, note, links = "", "", []
    cart = cartridge_of(game)
    if cart:
        cartridge, model = cart
        released = game.get("status") == "released"
        poster = f'cartridges/posters/{"" if released else "opaque/"}{cartridge}.webp'
        if (ROOT / poster).is_file():
            # The thumbnail shows whichever object the reader has put away.
            front = f"{directory}/front.webp?v={version_of(directory + '/front.webp')}"
            art = (f'<button type="button" class="shelf-thumb" aria-labelledby="switch-{slug}">'
                   f'<img class="art" src="{poster}?v={version_of(poster)}" width="960" height="1093"'
                   f' alt="{attr(title)} cartridge" loading="lazy" data-box-art="{front}"></button>')
            frames = f"cartridges/posters/opaque/{cartridge}/"
            spin = f' data-spin="{frames}"' if not released and (ROOT / frames / "00.webp").is_file() else ""
            links.append(f'<a class="shelf-switch" id="switch-{slug}" href="cartridges/#{cartridge}" data-model="{attr(model)}?v={version_of(model)}"'
                         f' data-released="{str(released).lower()}"{spin}>Switch to cartridge</a>')
    if "story" in game:
        note = f'<p class="shelf-platform">In development for {attr(game["platform"])}</p>'
        links.append(f'<a href="{feature_url(game["story"])}">Read the Weekend Feature</a>')
        links.append(development_art(game))
    else:
        links.append(f'<a href="{manual_url(game)}">Read manual</a>' if has_manual(game)
                     else '<span class="shelf-coming">Manual coming</span>')
        links.append(manual_pdf_link(game))
        links.append(f'<a href="{game_url(game)}">Game page</a>')
        original = game.get("emulator_art", {}).get("original")
        if original:
            links.append(f'<a href="{attr(original["box"])}">Original red box</a>')
    return f'''          <div id="contents-{slug}" class="shelf-contents" data-box="{slug}" hidden>{art}
            <div>
              <h3>{title}</h3>{note}
              <div class="shelf-links">{" ".join(filter(None, links))}</div>
            </div>
          </div>'''


def shelf(games):
    """C3, above Accessibility: every game box standing spine out between two stone lions, in the
    paper's game order. script.js pulls a box off the shelf when its spine is clicked and puts it back
    on the next click. The shelf grows on its own as games get box faces."""
    boxes, captions = [], []
    for g in [*games, *development_boxes()]:
        d = box_dir(g)
        if not d:
            continue
        faces = "".join(box_face(d, name, cls) for name, cls in BOX_FACES)
        size = " shelf-playdate" if g.get("platform") == "Playdate" else ""
        boxes.append(f'''            <li class="shelf-slot{size}" style="--box:{INK_HEX[g["ink"]]}">
              <button type="button" class="shelf-box" data-box="{g["slug"]}" aria-pressed="false" aria-controls="contents-{g["slug"]}" aria-label="{attr(g["title"])} box art">
                <span class="carton">{faces}</span>
              </button>
            </li>''')
        captions.append(shelf_caption(g, d))
    if not boxes:
        return ""
    return f'''      <!-- C3 THE BOX SHELF: one box per game with box faces (BOX_DIRS in build.py); script.js takes them down -->
      <section class="shelf-sec" id="shelf" aria-labelledby="shelf-hed">
        <header class="section-head">
          <p class="section-label">The Box Shelf <span class="folio">Page C3</span></p>
          <h2 class="hed hed-lg" id="shelf-hed">We prefer the term “periodicals shelf”</h2>
          <p class="deck">Click a spine to take a box down. Drag or swipe it to turn it around. Click it again to put it back.</p>
        </header>
        <div class="shelf">
          <div class="shelf-row">
            <img class="bookend bookend-l" src="assets/shelf/lion.svg" width="240" height="200" alt="">
            <ol class="shelf-boxes">
{chr(10).join(boxes)}
            </ol>
            <img class="bookend bookend-r" src="assets/shelf/lion.svg" width="240" height="200" alt="">
            <div class="shelf-board" aria-hidden="true"><i class="board-top"></i><i class="board-edge"></i></div>
            <div class="shelf-cart" hidden
              data-runtime="cartridges/runtime/three-viewer.min.js?v={version_of('cartridges/runtime/three-viewer.min.js')}"
              data-finishes="cartridges/finishes.js?v={version_of('cartridges/finishes.js')}"
              data-script="cartridges/shelf-cartridge.js?v={version_of('cartridges/shelf-cartridge.js')}">
              <img class="shelf-cart-still" alt="">
              <canvas aria-label="Cartridge. Drag to turn it." tabindex="0"></canvas>
            </div>
          </div>
          <div class="shelf-nav" role="group" aria-label="Browse the shelf" hidden>
            <button type="button" class="shelf-prev" aria-label="Previous box">
              <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M21 12H3m8-8-8 8 8 8"/></svg>
            </button>
            <span class="shelf-position"></span>
            <button type="button" class="shelf-next" aria-label="Next box">
              <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 12h18m-8-8 8 8-8 8"/></svg>
            </button>
          </div>
          <div class="shelf-caption" aria-live="polite">
{chr(10).join(captions)}
          </div>
        </div>
      </section>'''


def fill(template, values):
    out = template
    for key, value in values.items():
        out = out.replace("{{" + key + "}}", value)
    if "{{" in out:
        raise SystemExit("Unfilled placeholder in template: " + out[out.index("{{"):out.index("{{") + 40])
    return out


def repo_url(game):
    return f"https://github.com/The-Color-Pages/{game['repo']}"


def release_summary(games, repos=False):
    """Distinguish full releases from public previews and unplayable projects."""
    released = [g for g in games if status(g) == "released"]
    previews = [g for g in games if status(g) != "released" and latest_update(g)]
    coming = [g["title"] for g in games if g not in released and g not in previews]
    coming.extend(story["pitch"]["label"] for story in works_in_progress())
    titles = words(f'<a href="{repo_url(g)}">{attr(g["title"])}</a>'
                   if repos and g.get("repo") else attr(g["title"]) for g in released)
    text = f"The Color Pages has released {number(len(released))} {'game' if len(released) == 1 else 'games'}"
    text += f": {titles}." if titles else "."
    if previews:
        names = words(f'<a href="{game_url(g)}">{attr(g["title"])}</a>' if repos else attr(g["title"]) for g in previews)
        noun = "preview" if len(previews) == 1 else "previews"
        text += f" <br>Try {number(len(previews))} public {noun}: {names}."
    if coming:
        names = words(attr(title) for title in coming)
        noun, verb = ("title", "is") if len(coming) == 1 else ("titles", "are")
        text += f" <br>{number(len(coming)).capitalize()} other {noun}, {names}, {verb} in development."
    return text


def game_credit(game):
    """Keep the individual game's repository link with its credits."""
    if game and game.get("repo"):
        return (f'{attr(game["title"])}’s public builds and release history are in '
                f'<a href="{repo_url(game)}">{game["repo"]}</a> on GitHub. ')
    if game:
        return f"{attr(game['title'])} doesn’t have a public repository yet. "
    return ""


def colophon(games, root="", game=None, access=""):
    """The paper's shared footer. Inside pages link the nameplate back to the front."""
    return fill(COLOPHON_TEMPLATE.read_text(encoding="utf-8").rstrip(), {
        "nameplate": f'<a href="{root}">The Color Pages</a>' if root else "The Color Pages",
        "releases": release_summary(games, repos=not root),
        "access": "\n" + access if access else "",
        "game_credit": game_credit(game),
    })


def around_town(games, root=""):
    """What's out and about: beta games, listed like events with a way to play and a way to report
    back, then games in pre-release and games coming soon, which point to their pages."""
    when = {"beta": "Open beta <span>·</span> Now playing",
            "pre-release": "Pre-release <span>·</span> In the works",
            "coming-soon": "Coming soon"}
    events = []
    for kind in ("beta", "pre-release", "coming-soon"):
        for g in (g for g in games if status(g) == kind):
            if kind == "beta":
                links = []
                if g.get("play"):
                    links.append(f'<a href="{attr(g["play"])}">Play the beta</a>')
                if g.get("repo"):
                    links.append(f'<a href="{repo_url(g)}/issues">Report a bug</a>')
                text = f'Version {g["version"]}. {g["card"]["blurb"]}'
            else:
                links = [f'<a href="{game_url(g, root)}">Read about it on {g["page"]}</a>']
                text = g["card"]["blurb"]
                if g.get("play"):
                    links.append(f'<a href="{attr(g["play"])}">Play the beta</a>')
            spot = ""
            if g["slug"] == "air-and-fir":
                spot = (f'\n              <img class="holiday-coupe" src="{root}assets/ephemera/christmas/web/air-and-fir-coupe.webp" '
                        'width="1200" height="631" alt="">')
            events.append(f'''            <li class="event ev-{g["ink"]}">
              <p class="event-when">{when[kind]}</p>{spot}
              <h4><a href="{game_url(g, root)}">{g["title"]}</a></h4>
              <p>{text}</p>
              <p class="links">{" · ".join(links)}</p>
            </li>''')
    if not events:
        return ""
    return f'''        <aside class="around-town holiday-town" aria-labelledby="around-town-hed">
          <h3 id="around-town-hed">Around Town</h3>
          <ul>
{chr(10).join(events)}
          </ul>
        </aside>'''


MINIS = {}  # build() puts data["minis"] here so every page's Games menu can list them.
FEATURE = {}  # build() puts data["feature"] here so every page's Weekend Features menu can list the stories.


def pennant_title(title, image_prefix, width, height):
    return f'''        <h1 class="feature-pennants">
          <span class="visually-hidden">{attr(title)}</span>
          <img class="pennants-color" src="{image_prefix}-color.webp" alt="" width="{width}" height="{height}">
          <img class="pennants-ink" src="{image_prefix}-ink.webp" alt="" width="{width}" height="{height}">
        </h1>'''


def works_in_progress():
    """Games covered by the desk before they have their own game pages."""
    return [f for f in FEATURE.get("data", {}).get("stories", []) if "pitch" in f]


def development_boxes():
    """Group the development boxes by platform without adding games to the release catalog."""
    boxes = []
    for story in works_in_progress():
        pitch = story["pitch"]
        if "box_slug" in pitch and box_dir({"slug": pitch["box_slug"]}):
            boxes.append({"slug": pitch["box_slug"], "title": pitch["label"], "ink": pitch["ink"],
                          "platform": pitch["platform"], "story": story, "status": "pre-release"})
    return sorted(boxes, key=lambda game: game["platform"])


def development_features():
    """Give the new games a permanent place outside the rotating B1 slot."""
    stories = []
    for f in works_in_progress():
        pitch = f["pitch"]
        stories.append(f'''          <article>
            <a href="{feature_url(f)}">
              {img({**f["hero"], "alt": ""}, small=800)}
              <p class="work-platform">{attr(pitch["platform"])}</p>
              <h3 class="hed">{attr(pitch["label"])}</h3>
              <p>{f["headline"]}</p>
            </a>{pitch_box_link(pitch)}
          </article>''')
    if not stories:
        return ""
    return f'''      <section id="works-in-progress" class="works" aria-labelledby="works-hed">
        <h2 id="works-hed" class="section-label">Works in Progress <span class="folio">Weekend Features</span></h2>
        <div class="works-stories">
{chr(10).join(stories)}
        </div>
      </section>'''


def features_index(data, games):
    """features/: every Weekend Feature, newest first, so past stories stay easy to find after B1 moves on."""
    root = "../"
    by_slug = {g["slug"]: g for g in games}
    sec = data["feature"]
    stories = sorted(sec["stories"], key=lambda x: x["date"], reverse=True)
    entries = []
    for f in stories:
        ink, subject = feature_subject(f, by_slug, root)
        if "pitch" not in f:
            subject = "About " + subject
        hero = f["hero"]
        entries.append(f'''          <article class="m-entry fa-entry sec-{ink}">
            <a class="fa-thumb" href="{f["slug"]}/" tabindex="-1" aria-hidden="true">{img({**hero, "alt": ""}, root=root, small=800)}</a>
            <p class="kickers"><span class="kicker k-{ink}">{f["kicker"]}</span></p>
            <h2 class="hed hed-sm"><a href="{f["slug"]}/">{f["headline"]}</a></h2>
            <p class="fa-deck">{f["deck"]}</p>
            <p class="fa-meta"><time datetime="{f["date"]}">{long_date(f["date"])}</time><span>·</span>{subject}</p>
          </article>''')
    main = f'''      <header class="section-head">
{pennant_title("Weekend Feature", root + "assets/features/weekend-feature", 792, 132)}
        <p class="deck">Our love letters to games, puzzles and newspapers, with an occasional peek at a work in progress. Here are all {number(len(stories))}, newest first.</p>
      </header>
      <section class="m-grid fa-grid" aria-label="Weekend Features">
{chr(10).join(entries)}
      </section>'''
    return page(games, root, "features/", "Weekend Feature",
                "Every Weekend Feature in The Color Pages, newest first.", f"Section B <span>·</span> {sec['label']}", main,
                stylesheet="features/archive.css")


def nav(games, root, here=None, front=False, minis=None):
    """The section bar under the press strip. Every collection of games (the cartridges, the
    Special Features line and the Minis) sits in one Games menu, laid out in columns like a
    newspaper's games page. Boxes, manuals and hardware are reached from the bar or the paper. It is a details element, so tap, click and
    keyboard all work without script. `here` is the current page's path, marked with aria-current."""
    def link(path, label, folio="", note=""):
        current = ' aria-current="page"' if path == here else ""
        tail = f' <span class="folio">{folio}</span>' if folio else ""
        extra = f' <span class="menu-note">{note}</span>' if note else ""
        return f'<a href="{attr(root + path or "./")}"{current}>{label}{extra}{tail}</a>'

    def column(title, items):
        rows = "\n".join(f"                <li>{link(*item)}</li>" for item in items)
        return f'''            <div class="menu-col">
              <p class="menu-hed">{title}</p>
              <ul>
{rows}
              </ul>
            </div>'''

    def note(g):
        if status(g) == "pre-release" and latest_update(g):
            return "Preview"
        return {"released": "", "beta": "Beta", "pre-release": "Coming", "coming-soon": "Coming"}[status(g)]

    main = [g for g in games if g.get("line") != "special"]
    special = [g for g in games if g.get("line") == "special"]
    minis = minis or MINIS.get("data")
    cols = [column("Cartridges", [(f"games/{g['slug']}/", g["title"], g["page"], note(g)) for g in main]),
            column("Special Features", [(f"games/{g['slug']}/", g["title"], g["page"], note(g)) for g in special]
                   + [("special-features/", "The section", "S1")])]
    if minis:
        cols.append(column("Minis", [(f"minis/{m['slug']}/", m["title"], m["folio"]) for m in minis["items"]]
                           + [("minis/", "All the minis", "N")]))
    if works_in_progress():
        cols.append(column("In Development", [(feature_url(f), attr(f["pitch"]["label"]), "", f["pitch"]["platform"])
                                              for f in works_in_progress()]))
    active = " is-here" if (here or "").startswith(("games/", "special-features/", "minis/")) else ""
    games_menu = f'''        <details class="menu menu-wide{active}">
          <summary>Games</summary>
          <div class="menu-panel">
{chr(10).join(cols)}
          </div>
        </details>'''
    out = [] if front else [f"        {link('', 'Front Page')}"]
    out.append(games_menu)
    out.append(features_menu(games, root, here, link))
    out.append(f"        {link('box-scores/', 'Box Scores')}")
    if not front:
        out.append(f"        {link('manuals/', 'Manuals')}")
    out.append(f"        {link('play-on-hardware/', 'Play on Hardware')}")
    out.append('        <a href="https://github.com/The-Color-Pages">GitHub</a>')
    return "\n".join(out)


def features_menu(games, root, here, link):
    """Weekend Features in the section bar: a menu of every story, grouped by the game it is about,
    in the paper's game order and newest first within each game, ending with the archive page."""
    stories = FEATURE.get("data", {}).get("stories", [])
    groups = []
    sections = [(g["slug"], g["title"]) for g in games]
    sections.append((None, "Works in Progress"))
    for slug, title in sections:
        mine = [x for x in stories if x.get("game") == slug]
        mine.sort(key=lambda x: x["date"], reverse=True)
        if mine:
            rows = "\n".join(f"                <li>{link(feature_url(x), x['index_line'])}</li>" for x in mine)
            groups.append(f'''            <div class="menu-group">
              <p class="menu-hed">{title}</p>
              <ul>
{rows}
              </ul>
            </div>''')
    active = " is-here" if (here or "").startswith("features/") else ""
    return f'''        <details class="menu menu-wide menu-features{active}">
          <summary>Weekend Features</summary>
          <div class="menu-panel">
            <div class="menu-groups">
{chr(10).join(groups)}
            </div>
            <p class="menu-all">{link("features/", "Every Weekend Feature", "B")}</p>
          </div>
        </details>'''


def download_rows(games, root):
    """One row per game for the Play on Hardware listings: browser, .gbc and .pocket, or "Coming"."""
    coming = '<span class="dl-soon">Coming</span>'
    rows = []
    for g in games:
        files = downloads(g)
        if not playable(g):
            update = latest_update(g)
            edition = update_label(update) if update else "In development"
        else:
            v = g["version"]
            edition = ("Beta, " if status(g) == "beta" else "") + (v if not v[0].isdigit() else f"Version {v}")

        def cell(url, label):
            return f'<a href="{attr(url)}">{label}</a>' if url else coming

        rows.append(f'''              <tr>
                <th scope="row"><a href="{game_url(g, root)}">{attr(g["title"])}</a><span class="dl-meta">{edition} · Page {g["page"]}</span></th>
                <td>{cell(files["html"], "Download HTML") if files["html"] else cell(g.get("play"), "Play" if playable(g) else "Play beta")}</td>
                <td>{cell(files["gbc"], ".gbc")}</td>
                <td>{cell(files["pocket"], ".pocket")}</td>
              </tr>''')
    return "\n".join(rows)


def hardware_page(games):
    root = "../"
    released = [g for g in games if playable(g)]

    def link_list(pairs):
        return " · ".join(f'<a href="{attr(u)}">{t}</a>' for t, u in pairs if u)

    no_pocket = [g["title"] for g in released if not downloads(g)["pocket"]]
    pocket_missing = ""
    if no_pocket:
        verb = "doesn’t" if len(no_pocket) == 1 else "don’t"
        noun = "a Pocket build" if len(no_pocket) == 1 else "Pocket builds"
        pocket_missing = f" {words(no_pocket)} {verb} have {noun} yet."
    values = {
        "links_play": link_list((attr(g["title"]) + ("" if playable(g) else " beta"), g.get("play")) for g in games),
        "pocket_missing": pocket_missing,
        "downloads": download_rows(games, root),
    }
    main = fill((ROOT / "src" / "hardware.template.html").read_text(encoding="utf-8"), values)
    return page(games, root, "play-on-hardware/", "Play on Hardware",
                "How to play the games from The Color Pages in a browser, on ModRetro Chromatic, on Analogue Pocket or in an emulator.",
                "Service Journalism <span>·</span> Page D1", main)


def page(games, root, path, title, description, section, main, scripts="", game=None, stylesheet=None, share_art=None):
    og_image = '<meta property="og:image" content="https://the-color-pages.github.io/the-color-pages/assets/boxes/og.jpg">'
    if share_art:
        og_image = f'''<meta property="og:image" content="https://the-color-pages.github.io/the-color-pages/{attr(share_art["src"])}">
  <meta property="og:image:width" content="{share_art["width"]}">
  <meta property="og:image:height" content="{share_art["height"]}">
  <meta property="og:image:alt" content="{attr(share_art["alt"])}">'''
    return fill(PAGE_TEMPLATE.read_text(encoding="utf-8"), {
        "title": attr(title),
        "description": attr(description),
        "og_image": og_image,
        "root": root,
        "section": section,
        "nav": nav(games, root, path),
        "main": main,
        "colophon": colophon(games, root, game),
        "scripts": scripts,
        "section_stylesheet": (f'\n  <link rel="stylesheet" href="{root}{stylesheet}?v={version_of(stylesheet)}">'
                               if stylesheet else ""),
        "v_styles": version_of("styles.css"),
        "v_script": version_of("script.js"),
    })


def releases_of(game):
    path = ROOT / "data" / "releases" / f"{game['slug']}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def changelog(game):
    rel = releases_of(game)
    head = '''          <header class="cl-head">
            <p class="section-label">From the Changelog</p>
            <h2 class="hed hed-md">Release Notes</h2>
          </header>'''
    if not rel:
        when = "when its first build ships" if not playable(game) else "when it cuts its first GitHub release"
        return f'''{head}
          <p class="cl-empty">No releases yet. The desk will print {attr(game["title"])}’s release notes here {when}.</p>'''
    items = []
    ids = {i for i, _ in manual_toc(manual_body(game))} if has_manual(game) else set()
    readme = re.compile(r'href="https://github\.com/The-Color-Pages/' + re.escape(game["repo"])
                        + r'(/blob/[^/"]+/README\.md)?(?:#([^"]*))?"')

    def to_manual(m):
        """Release notes point at the README as the game's guide; on the site that's the manual."""
        blob, frag = m.group(1), m.group(2)
        if not (blob or frag) or not has_manual(game):
            return m.group(0)
        return f'href="{manual_url(game, "../../")}{"#" + frag if frag in ids else ""}"'

    def relabel(notes):
        """…and the link says so: "the README" or "the v1.8.0 player guide" becomes "the manual"."""
        def label(m):
            text = m.group(2)
            if re.match(r"read\s", text, re.I):
                text = text.split()[0] + " the manual"
            elif re.search(r"readme", text, re.I):
                text = re.sub(r"readme", "manual", text, flags=re.I)
            elif re.search(r"guide", text, re.I):
                text = "the manual"
            return m.group(1) + text + m.group(3)
        return re.sub(r'(<a href="' + re.escape(manual_url(game, "../../")) + r'[^"]*">)([^<]*)(</a>)', label, notes)

    for i, r in enumerate(rel):
        stamp = ' <b class="stamp">Pre-release</b>' if r["prerelease"] else ""
        name = r["name"] if r["name"] != r["tag"] else ""
        title = f'{attr(r["tag"])}{" · " + attr(name) if name else ""}'
        items.append(f'''          <details class="release"{" open" if i < 2 else ""}>
            <summary><span class="rel-tag">{title}</span>{stamp}<span class="rel-date">{long_date(r["date"])}</span></summary>
            <div class="rel-notes">
{lazy_images(relabel(readme.sub(to_manual, r["notes"].strip())))}
            </div>
            <p class="links"><a href="{attr(r["url"])}">{attr(r["tag"])} on GitHub</a></p>
          </details>''')
    repo = game["repo"]
    return f'''{head}
{chr(10).join(items)}
          <p class="links cl-all"><a href="https://github.com/The-Color-Pages/{repo}/releases">Every release of {attr(game["title"])} on GitHub</a></p>'''


def art_png(game, kind):
    """Full-size PNGs of the cover illustration and the box front, sized for emulator front-ends."""
    if kind in game.get("emulator_art", {}):
        return game["emulator_art"][kind]
    return f'assets/{game["cover"]["src"].split("/")[1]}/{kind}-art.png'



def cartridge_of(game):
    """(cartridge slug, model path) for a game, or None when it has no 3D cartridge yet."""
    if game.get("platform") == "Playdate":
        return None
    cart = game.get("cartridge_slug", game["slug"])
    model = game.get("cartridge_model", f"cartridges/models/{cart}.glb")
    return (cart, model) if (ROOT / model).is_file() else None


def extras(game, root):
    """The Box Scores page's downloads for one game, in three groups: the box and cartridge to look at,
    artwork for emulator front-ends, and the manual. Play, ROMs, release notes and GitHub are on the game page."""
    title = attr(game["title"])
    look = []
    if box_dir(game):
        look.append(f'<a href="{root}?box={attr(game["slug"])}#shelf">Take the box down</a>')
    cart = cartridge_of(game)
    if cart:
        look.append(f'<a href="{root}cartridges/#{attr(cart[0])}">Spin the cartridge</a>')
    original = game.get("emulator_art", {}).get("original")
    if original:
        look.append(f'<a href="{root}{attr(original["box"])}">Original red box</a>')
        look.append(f'<a href="{root}{attr(original["cartridge"])}">Original red cartridge</a>')
    art = [f'<a href="{root}{art_png(game, "cover")}" download="{title} cover art.png">Cover art (PNG)</a>',
           f'<a href="{root}{art_png(game, "box")}" download="{title} box art.png">Box art (PNG)</a>']
    pack = game.get("emulator_art", {}).get("pack")
    if pack:
        art.append(f'<a href="{root}{attr(pack)}" download>Artwork pack (ZIP)</a>')
    if original:
        art.append(f'<a href="{root}{attr(original["front"])}" download="{attr(game["emulator_art"]["rom_stem"])}.png">Original red box front (PNG)</a>')
    manual = [f'<a href="{manual_url(game, root)}">Read the manual <span class="folio">{manual_page_no(game)}</span></a>'
              if has_manual(game) else '<span class="dl-soon">Manual coming</span>']
    if game.get("manual_pdf"):
        manual.append(manual_pdf_link(game, root).replace("Download print manual (PDF)", "Print manual (PDF)"))

    def group(name, links):
        if not links:
            return ""
        items = "".join(f"<li>{x}</li>" for x in links)
        return f'''
              <div class="bs-group"><p class="bs-group-hed">{name}</p><ul>{items}</ul></div>'''
    return group("Look it over", look) + group("For emulators", art) + group("Manual", manual)


def development_gallery(root):
    """Box Scores prints the new boxes alongside the stories, before a game has a scorecard."""
    cards = []
    for g in development_boxes():
        slug, title = g["slug"], attr(g["title"])
        landscape = g["platform"] == "Playdate"
        width, height = (1200, 660) if landscape else (576, 732)
        links = [pitch_box_link(g["story"]["pitch"], root)]
        cart = cartridge_of(g)
        if cart:
            links.append(f'<a href="{root}cartridges/#{cart[0]}">Spin the cartridge</a>')
        links.append(development_art(g, root))
        cards.append(f'''          <article class="bs-card sec-{g["ink"]}{" bs-wide" if landscape else ""}" id="{slug}">
            <a class="bs-art" href="{root}?box={slug}#shelf"><img class="art" src="{root}{box_dir(g)}/front.webp" width="{width}" height="{height}" alt="{title} box art" loading="lazy"></a>
            <div class="bs-group">
              <p class="bs-group-hed">{attr(g["platform"])}</p>
              <h3 class="hed hed-sm">{title}</h3>
              <ul>{"".join(f"<li>{link}</li>" for link in links if link)}</ul>
              <p class="bs-gateway"><a href="{feature_url(g["story"], root)}">Read the Weekend Feature</a></p>
            </div>
          </article>''')
    if not cards:
        return ""
    return f'''
      <section class="works" aria-labelledby="works-hed">
        <h2 class="section-label" id="works-hed">Works in Progress <span class="folio">Box art</span></h2>
        <div class="bs-grid">
{chr(10).join(cards)}
        </div>
      </section>'''


def box_scores_page(games):
    """box-scores/ (C2): every game's box score, with the downloads that aren't the game itself:
    the 3D box and cartridge, emulator artwork and the manuals. Each card leads back to its game page."""
    root = "../"
    cards = []
    for g in games:
        box = thumb(g.get("emulator_art", {}).get("box_preview", art_png(g, "box")), 480)
        cards.append(f'''        <article class="bs-card sec-{g["ink"]}" id="{g["slug"]}">
          <a class="bs-art" href="{game_url(g, root)}"><img class="art" src="{root}{attr(box)}" width="576" height="732" alt="{attr(g["title"])} box art" loading="lazy"></a>
          <div class="bs-body">
{box_score(g)}
            {f'<p class="bs-note">{attr(g["emulator_art"]["description"])}</p>' if g.get("emulator_art") else ""}
            <div class="bs-extras">{extras(g, root)}
            </div>
            <p class="bs-gateway"><a href="{game_url(g, root)}">Play, download and release notes on page {g["page"]}</a></p>
          </div>
        </article>''')
    main = f'''      <header class="section-head">
{pennant_title("Box Scores", root + "assets/box-scores/title", 594, 198)}
        <p class="deck">The facts on every game, with its box and cartridge to turn over, artwork for your emulator and the manual. To play or download a game, turn to its page.</p>
      </header>
      <section class="bs-grid" aria-label="Box scores">
{chr(10).join(cards)}
      </section>{development_gallery(root)}'''
    return page(games, root, "box-scores/", "Box Scores",
                "Box scores for every game in The Color Pages, with 3D boxes and cartridges, emulator artwork and manuals.",
                "Section C <span>·</span> Page C2", main, stylesheet="features/archive.css")


def game_page(game, games):
    root = "../../"
    ink = game["ink"]
    i = games.index(game)
    prev_g, next_g = games[i - 1] if i else None, games[i + 1] if i + 1 < len(games) else None
    p, f, cover = game["plate"], game["figure"], game["cover"]
    # The cover art leads the page and the box art tops the sidebar. A sidebar figure that is the cover art is dropped.
    side = "" if f["src"] == cover["src"] or pairs_with_plate(game) else f'''
          <figure>
            {img(f, root=root)}
            <figcaption>{f["caption"]}</figcaption>
          </figure>'''
    development = ""
    if game.get("development_note"):
        development = f'\n          <p class="development-note"><strong>In development.</strong> {game["development_note"]}</p>'
    keys = "\n".join(
        f'              <li><span class="tile t-{tone}">{mark}</span><span>{text}</span></li>'
        for mark, tone, text in game["keybox"]["rows"])
    turn = []
    if prev_g:
        turn.append(f'<a class="turn-prev" href="{game_url(prev_g, root)}"><span class="folio">{prev_g["page"]}</span> {prev_g["title"]}</a>')
    if next_g:
        turn.append(f'<a class="turn-next" href="{game_url(next_g, root)}">{next_g["title"]} <span class="folio">{next_g["page"]}</span></a>')
    main = f'''      <section class="story-row game-lead sec-{ink}" aria-labelledby="hed">
        <div class="plates">
          <figure class="cover">
            {img({**cover, "alt": f'{game["title"]} cover art'}, lazy=False, root=root, cls="art", small=800)}
            <figcaption><span class="cap-label">Plate 1.</span> {attr(game["title"])} cover art</figcaption>
          </figure>
          {plate_figure(game, "Plate 2.", root)}
        </div>

        <article class="story">
          <p class="story-top"><span class="kickers">{line_mark(game)}<span class="kicker k-{ink}">{game["section"]}</span></span><span class="folio">Page {game["page"]}</span></p>
          <h1 class="hed hed-xl" id="hed">{game["headline"]}</h1>
          <p class="deck">{game["deck"]}</p>
          <p class="byline">{byline(game)}</p>
          <div class="copy cols-2">
{paragraphs(game["copy"])}
          </div>{development}
          <p class="actions">
{actions(game, root, gateway=True)}
          </p>
        </article>

        <aside class="briefs" aria-label="{attr(game["title"])} at a glance">
          <figure class="box-art">
            <img class="art" src="{root}{thumb(game.get("emulator_art", {}).get("box_preview", art_png(game, "box")), 480)}" width="576" height="732" alt="{attr(game["title"])} box art" loading="lazy">
            <figcaption>{attr(game["title"])} box art <a class="credit" href="{root}box-scores/#{game["slug"]}">Art and manual downloads</a></figcaption>
          </figure>{side}
          <div class="clue-key">
            <h3>{game["keybox"]["title"]}</h3>
            <ul>
{keys}
            </ul>
          </div>
        </aside>
      </section>

      <section class="game-more">
        <div class="game-score">
          <p class="section-label">The Box Score</p>
{box_score(game)}
          <p class="links"><a href="{root}box-scores/#{game["slug"]}">The box, the cartridge, emulator artwork and the manual, on Box Scores</a></p>
        </div>
        <div class="changelog" id="changelog">
{changelog(game)}
        </div>
      </section>

      <nav class="turn" aria-label="Turn the page">
        {(chr(10) + "        ").join(turn)}
      </nav>'''
    desc = re.sub(r"<[^>]+>", "", game["deck"])
    return page(games, root, f"games/{game['slug']}/", f'{game["title"]}: {re.sub(r"<[^>]+>|&nbsp;", " ", game["headline"])}',
                desc, f'Section A <span>·</span> Page {game["page"]}', main, game=game)


def manual_toc(body):
    return re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)


def manual_body(game):
    source = manual_source(game)
    if source is None:
        return ""
    body = source.read_text(encoding="utf-8")
    if source.suffix == ".html":
        return lazy_images(body)
    book = json.loads(body)

    def instructions(rows):
        items = (f'<li><strong>{attr(label)}</strong> — {attr(text)}</li>' for label, text in rows)
        return "<ul>" + "".join(items) + "</ul>"

    parts = []
    for page_no, chapter in enumerate(book["pages"], start=2):
        title = attr(chapter["title"])
        parts.extend((
            f'<h2 id="page-{page_no}">{title}</h2>',
            f'<p>{attr(chapter["intro"])}</p>',
            f'<figure class="plate"><img src="../../{attr(chapter["image"])}" width="320" height="288" '
            f'loading="lazy" alt="{attr(game["title"])} gameplay, {attr(chapter["kicker"])}">'
            f'<figcaption>{attr(chapter["caption"])}</figcaption></figure>',
            instructions(chapter["rows"]),
        ))
        if chapter.get("note"):
            parts.append(f'<p>{attr(chapter["note"])}</p>')
    parts.extend((f'<h2 id="reference">{attr(book["reference_title"])}</h2>', instructions(book["reference"])))
    return "\n".join(parts)


def manual_page(game, games):
    root = "../../"
    ink = game["ink"]
    folio = manual_page_no(game)
    head = f'''      <header class="section-head manual-head sec-{ink}">
        <p class="section-label">The Manuals <span class="folio">Page {folio}</span></p>
        <p><span class="kickers kickers-c">{line_mark(game)}<span class="kicker k-{ink}">{game["section"]}</span></span></p>
        <h1 class="hed hed-xl">{game["title"]}</h1>
        <p class="deck">How to play, from the moment the power light comes on.</p>
      </header>'''
    if not has_manual(game):
        main = f'''{head}
      <div class="manual-coming">
        <span class="num n-{ink}">{folio}</span>
        <h2 class="hed hed-md">Manual Coming</h2>
        <p>{game["title"]} is in pre-release. Its manual prints here when the game ships. Until then, the story on <a href="{game_url(game, root)}">page {game["page"]}</a> has the basics.</p>
      </div>'''
    else:
        body = manual_body(game)
        toc = "\n".join(f'            <li><a href="#{i}">{t}</a></li>' for i, t in manual_toc(body))
        more = [f'<a href="{game_url(game, root)}">The story, page {game["page"]}</a>']
        pdf = manual_pdf_link(game, root)
        if pdf:
            more.append(pdf)
        if game.get("play"):
            more.append(f'<a href="{attr(game["play"])}">Play in your browser</a>')
        if game.get("manual"):
            source = (f'Reprinted from the game’s README, which carries its own license. Source and release notes are on '
                      f'<a href="{game_url(game, root)}#changelog">page {game["page"]}</a>.')
        else:
            source = (f'From the Games Desk, The Color Pages. '
                      f'<a href="{root}?box={attr(game["slug"])}#shelf">Return to the box and cartridge</a>.')
        main = f'''{head}
      <div class="manual-layout sec-{ink}">
        <nav class="index manual-toc" aria-label="In this manual">
          <h3>In this manual</h3>
          <ol>
{toc}
          </ol>
          <p class="links">{"<br>".join(more)}</p>
        </nav>
        <article class="manual">
{body.strip()}
          <p class="manual-source">{source}</p>
        </article>
      </div>'''
    return page(games, root, f"manuals/{game['slug']}/", f'{game["title"]} manual',
                f'How to play {game["title"]}: controls, modes and scoring.',
                f'The Manuals <span>·</span> Page {folio}', main)


def manuals_index(games):
    root = "../"
    entries = []
    for g in games:
        folio = manual_page_no(g)
        if has_manual(g):
            toc = "".join(f'<li>{t}</li>' for _, t in manual_toc(manual_body(g)))
            pdf = manual_pdf_link(g, root, "btn btn-ghost")
            body = (f'<ol class="m-toc">{toc}</ol>\n            <p class="actions">'
                    f'<a class="btn" href="{g["slug"]}/">Read the manual</a> {pdf}</p>')
        else:
            body = '<p class="m-soon">Prints when the game ships.</p>\n            <p class="actions"><span class="btn btn-off">Manual coming</span></p>'
        entries.append(f'''          <article class="m-entry sec-{g["ink"]}">
            <span class="num n-{g["ink"]}">{folio}</span>
            <p class="kickers">{line_mark(g)}<span class="kicker k-{g["ink"]}">{g["section"]}</span></p>
            <h2 class="hed hed-sm"><a href="{g["slug"]}/">{g["title"]}</a></h2>
            {body}
          </article>''')
    main = f'''      <header class="section-head">
        <p class="section-label">The Manuals <span class="folio">Section M</span></p>
        <h1 class="hed hed-xl">How to Play Every Game</h1>
        <p class="deck">Controls, modes and scoring for the cartridges on the shelf. Everything after the power switch, nothing before it.</p>
      </header>
      <section class="m-grid" aria-label="Manuals">
{chr(10).join(entries)}
      </section>'''
    return page(games, root, "manuals/", "The Manuals", "How to play every game in The Color Pages.",
                "The Manuals", main)


def special_features(data, games):
    root = "../"
    sf = data["special_features"]
    line = [g for g in games if g.get("line") == "special"]
    stills = "\n".join(f'''          <figure><img src="assets/{g.get("box_slug", g["slug"])}/poster.webp" alt="{attr(g["title"])} box art" width="540" height="648" loading="lazy"><figcaption>{g["title"]} box art</figcaption></figure>'''
                       for g in line)
    stories = []
    for g in line:
        f = g["figure"]
        stories.append(f'''        <article class="sf-story sec-{g["ink"]}">
          <a class="sf-cover" href="{game_url(g, root)}">{img(f, root=root, small=800)}</a>
          <div>
            <p class="story-top"><span class="kickers">{line_mark(g)}<span class="kicker k-{g["ink"]}">{g["section"]}</span></span><span class="folio">Page {g["page"]}</span></p>
            <h2 class="hed hed-lg"><a href="{game_url(g, root)}">{g["headline"]}</a></h2>
            <p class="deck">{g["deck"]}</p>
            <p class="byline">{byline(g)}</p>
{paragraphs(g["copy"][:1], "            ")}
            {jump(g, root)}
            <p class="actions">
{actions(g, root)}
            </p>
          </div>
        </article>''')
    text = "\n".join(f"        <p>{t}</p>" for t in sf["text"])
    main = f'''      <header class="section-head">
        <p class="section-label">{line_mark({"line": "special"})} <span class="folio">Section S · Page S1</span></p>
        <h1 class="hed hed-xl">{sf["headline"]}</h1>
        <p class="deck">{sf["deck"]}</p>
      </header>
      <div class="sf-intro">
{text}
      </div>

      <color-pages-shelf id="special-features" line="Special Features" heading="The Special Features Shelf">
        <section aria-label="Special Features boxes">
          <div class="sf-stills">
{stills}
          </div>
        </section>
      </color-pages-shelf>

      <section class="sf-stories" aria-label="Special Features games">
{chr(10).join(stories)}
      </section>'''
    # The same shelf as the front page, showing this line's boxes only.
    v = version_of("web-spin/box-shelf.js", "web-spin/box-shelf.css")
    return page(games, root, "special-features/", "Special Features", re.sub(r"<[^>]+>", "", sf["deck"]),
                "Special Features", main, f'  <script src="../web-spin/box-shelf.js?v={v}" defer></script>')


def minis_index(data, games):
    """The Minis section front. Each mini plays in the browser only, so there are no download links."""
    root = "../"
    m = data["minis"]
    source = next(g for g in games if g["slug"] == m["from"])
    entries = []
    for item in m["items"]:
        entries.append(f'''          <article class="m-entry mini-entry sec-{item["ink"]}">
            <a class="mini-still" href="{item["slug"]}/"><img class="px" src="../assets/minis/{item["slug"]}.png" width="160" height="144" alt="{attr(item["alt"])}" loading="lazy"></a>
            <span class="num n-{item["ink"]}">{item["folio"]}</span>
            <p class="kickers"><span class="kicker k-{item["ink"]}">Minis</span></p>
            <h2 class="hed hed-sm"><a href="{item["slug"]}/">{item["title"]}</a></h2>
            <p class="mini-hed">{item["headline"]}</p>
            <p>{item["text"]}</p>
            <p class="actions"><a class="btn" href="{item["slug"]}/">Play {item["title"]}</a></p>
          </article>''')
    text = "\n".join(f"        <p>{t}</p>" for t in m["text"])
    main = f'''      <header class="section-head">
        <p class="section-label">Minis <span class="folio">Section N</span></p>
        <h1 class="hed hed-xl">{m["headline"]}</h1>
        <p class="deck">{m["deck"]}</p>
      </header>
      <div class="sf-intro">
{text}
        <p>They come from <a href="{game_url(source, root)}">{source["title"]}</a>, page {source["page"]}.</p>
      </div>
      <section class="m-grid" aria-label="Minis">
{chr(10).join(entries)}
      </section>'''
    return page(games, root, "minis/", "Minis", re.sub(r"<[^>]+>", "", m["deck"]), "Minis", main)


def mini_page(data, games, item):
    m = data["minis"]
    source = next(g for g in games if g["slug"] == m["from"])
    controls = "\n".join(f'          <div><dt>{attr(action)}</dt><dd><kbd>{attr(keys)}</kbd></dd></div>'
                         for action, keys in item["controls"])
    return fill(MINI_TEMPLATE.read_text(encoding="utf-8"), {
        "ink": item["ink"],
        "title": attr(item["title"]),
        "description": attr(f"Play {item['title']}, a Prism Sudoku mini, in your browser. {re.sub(r'<[^>]+>', '', item['text'])}"),
        "headline": item["headline"],
        "folio": item["folio"],
        "text": item["text"],
        "ending": item["ending"],
        "controls": controls,
        "from": source["slug"],
        "from_title": attr(source["title"]),
        "from_page": source["page"],
        "v_css": version_of("minis/player/player.css"),
        "v_ui": version_of("minis/player/player-ui.js"),
        "v_binjgb": version_of("minis/player/binjgb.js", "minis/player/binjgb.wasm"),
        "v_script": version_of("minis/player/script.js"),
    })


def mini_config(item):
    keys = {"up": ["ArrowUp", "w"], "down": ["ArrowDown", "s"], "left": ["ArrowLeft", "a"],
            "right": ["ArrowRight", "d"], "a": ["Alt", "z", "j"], "b": ["Control", "k", "x"],
            "start": ["Enter"], "select": ["Shift"]}
    rom = ROOT / "minis" / item["slug"] / "game.gbc"
    if not rom.exists():
        raise SystemExit(f"minis/{item['slug']}/game.gbc is missing. Build it with tools/build_minis.py in prism-sudoku.")
    return json.dumps({
        "version": 1,
        # The hash keeps a browser from pairing a new page with a cached old ROM.
        "rom": f"game.gbc?v={version_of(rom.relative_to(ROOT))}",
        # Keep the old short-round records separate from full boards, lines and meters.
        "saveKey": f"the-color-pages.mini.{item['slug']}.sram.v2",
        "project": {"name": item["title"], "author": "The Color Pages"},
        "colorCorrection": "default",
        "customControls": keys,
    }, indent=2) + "\n"


def build_front(data):
    games = data["games"]
    by_slug = {g["slug"]: g for g in games}
    released = [g for g in games if playable(g)]
    f = latest_story(data)
    index = [(game_url(g), g["index_line"], g["page"]) for g in games]
    if works_in_progress():
        index.append(("#works-in-progress", "New games in development", "B"))
    index += [("#feature", f["index_line"], f["page"]),
              ("minis/", "More games: the minis", "N"), ("box-scores/", "Box scores, art and manuals", "C2"),
              ("#shelf", "The box shelf", "C3"),
              ("#access", f["sidebar"]["index_line"], "Foot"),
              ("play-on-hardware/", "Loading a cartridge", "D1"), ("manuals/", "How to play every game", "M1"),
              ("special-features/", data["special_features"]["index_line"], "S1")]

    titles = [g["title"] for g in released]
    meta = (f"Play {words(titles)} in your browser or on Game Boy Color. "
            "Read illustrated Weekend Features on games in development for Game Boy Color and Playdate.")
    og = "The Color Pages, a fictional newspaper with a very real games department."

    stories = front_stories(games)
    feature_html, access_html = feature(data, by_slug)
    return fill(TEMPLATE.read_text(encoding="utf-8"), {
        "meta_description": attr(meta),
        "og_description": attr(og),
        # The share image shows the main shelf's boxes only.
        "all_titles": attr(", ".join(g["title"] for g in games if g.get("line") != "special")),
        "nav": nav(games, "", None, front=True, minis=data["minis"]),
        "cards": "\n\n".join(card(g) for g in games if status(g) == "released"),
        "index": "\n".join(f'            <li><a href="{attr(u)}">{t}</a><span>{p}</span></li>' for u, t, p in index),
        "around_town": around_town(games),
        "top_stories": "\n\n".join(stories[:2]),
        "development": development_features(),
        "feature": feature_html,
        "third_story": "\n\n".join(stories[2:]),
        "shelf": shelf(games),
        "colophon": colophon(games, access=access_html),
        "v_styles": version_of("styles.css"),
        "v_christmas": version_of("assets/ephemera/christmas/front-page.css"),
        "v_script": version_of("script.js"),
    })


def build():
    """Every generated page, as {path relative to ROOT: html}."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    games = data["games"]
    MINIS["data"] = data["minis"]
    FEATURE["data"] = data["feature"]
    for g in games:
        # A game's version and release date follow its latest GitHub release once it has one.
        r = latest_release(g)
        if r:
            g["version"], g["released"] = r["tag"].lstrip("v"), r["date"]
    pages = {"index.html": build_front(data)}
    for g in games:
        pages[f"games/{g['slug']}/index.html"] = game_page(g, games)
        pages[f"manuals/{g['slug']}/index.html"] = manual_page(g, games)
    pages["manuals/index.html"] = manuals_index(games)
    pages["cartridges/status.js"] = cartridge_status(games)
    pages["special-features/index.html"] = special_features(data, games)
    pages["play-on-hardware/index.html"] = hardware_page(games)
    pages["box-scores/index.html"] = box_scores_page(games)
    pages["minis/index.html"] = minis_index(data, games)
    pages["features/index.html"] = features_index(data, games)
    for story in data["feature"]["stories"]:
        pages[f"features/{story['slug']}/index.html"] = feature_page(data, games, story)
    for item in data["minis"]["items"]:
        pages[f"minis/{item['slug']}/index.html"] = mini_page(data, games, item)
        pages[f"minis/{item['slug']}/gbstudio.json"] = mini_config(item)
    return pages


if __name__ == "__main__":
    pages = build()
    if "--check" in sys.argv:
        stale = [p for p, html_ in pages.items()
                 if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != html_]
        if stale:
            sys.exit("Out of date: " + ", ".join(stale) + ". Run python3 build.py.")
        print(f"All {len(pages)} pages are up to date.")
    else:
        for p, html_ in pages.items():
            out = ROOT / p
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(html_, encoding="utf-8")
        print(f"Wrote {len(pages)} pages.")
