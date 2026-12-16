#!/usr/bin/env python3
"""Pull each game's manual and release notes from its public GitHub repository.

    pip install markdown-it-py==3.0.0
    python3 tools/sync_games.py      # then: python3 build.py

For every game in data/games.json with a `repo`, this writes

  data/manuals/<slug>.html    (games with a `manual` block) the README's gameplay sections, from the `manual.from` heading up to
                              (not including) the `manual.to` heading, rendered to HTML
  data/releases/<slug>.json   every published GitHub release, newest first, with its notes rendered

build.py reads those files, so the site builds offline and in CI without network access.
Set GITHUB_TOKEN to raise the API rate limit.
"""
import html
import json
import os
import pathlib
import re
import sys
import urllib.request

from markdown_it import MarkdownIt

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OWNER = "The-Color-Pages"


def get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "the-color-pages-sync"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def slugify(text):
    """GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def renderer():
    md = MarkdownIt("commonmark", {"html": True, "typographer": False}).enable(["table", "strikethrough"])

    def heading_open(self, tokens, idx, options, env):
        inline = tokens[idx + 1]
        slug = slugify(inline.content)
        seen = env.setdefault("ids", {})
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        tokens[idx].attrSet("id", slug if n == 0 else f"{slug}-{n}")
        return self.renderToken(tokens, idx, options, env)

    md.add_render_rule("heading_open", heading_open)
    return md


def section(markdown, start, stop):
    """Lines from the `## start` heading up to the next `## stop` heading, skipping fenced code."""
    out, on, fence = [], False, False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^##\s+(.+?)\s*#*$", line)
        if m:
            if m.group(1) == start:
                on = True
            elif stop and m.group(1) == stop:
                on = False
        if on:
            out.append(line)
    if not out:
        raise SystemExit(f"README has no '## {start}' heading")
    return "\n".join(out) + "\n"


def absolutize(fragment, repo, ref, local_ids):
    raw = f"https://raw.githubusercontent.com/{OWNER}/{repo}/{ref}/"
    blob = f"https://github.com/{OWNER}/{repo}/blob/{ref}/"
    readme = f"https://github.com/{OWNER}/{repo}#"
    old_repo = f"https://github.com/gastevens/{repo}"

    def fix(m):
        attr, url = m.group(1), html.unescape(m.group(2))
        # Older notes predate the repository transfers. Keep their original prose but
        # point links for this game at the organization's repository and browser player.
        if url.startswith(f"https://gastevens.github.io/{repo}/"):
            new = url.replace("gastevens.github.io", f"{OWNER.lower()}.github.io", 1)
        elif url == old_repo or url.startswith((old_repo + "/", old_repo + "#", old_repo + "?")):
            new = url.replace("/gastevens/", f"/{OWNER}/", 1)
        elif re.match(r"^(https?:|mailto:|//|data:)", url):
            new = url
        elif url.startswith("#"):
            new = url if url[1:] in local_ids else readme + url[1:]
        else:
            path = url.lstrip("./")
            if attr == "src" or path.endswith("?raw=true"):
                new = raw + path.replace("?raw=true", "")
            else:
                new = blob + path
        return f'{attr}="{html.escape(new, quote=True)}"'

    return re.sub(r'\b(src|href)="([^"]*)"', fix, fragment)


def sync(game, md):
    repo, slug, man = game["repo"], game["slug"], game.get("manual")
    if man:
        sync_manual(repo, slug, man, md)
    sync_releases(repo, slug, md)


def sync_manual(repo, slug, man, md):
    meta = json.loads(get(f"https://api.github.com/repos/{OWNER}/{repo}/commits/HEAD"))
    sha = meta["sha"]
    readme = get(f"https://api.github.com/repos/{OWNER}/{repo}/readme?ref={sha}",
                 accept="application/vnd.github.raw+json")
    env = {}
    body = md.render(section(readme, man["from"], man.get("to")), env)
    ids = set(re.findall(r'<h[1-6] id="([^"]+)"', body))
    body = absolutize(body, repo, sha, ids)
    (DATA / "manuals").mkdir(exist_ok=True)
    (DATA / "manuals" / f"{slug}.html").write_text(
        f"<!-- From {OWNER}/{repo} README.md at {sha[:12]}, '{man['from']}' up to '{man.get('to')}'. "
        f"Regenerate with tools/sync_games.py. -->\n{body}", encoding="utf-8")
    print(f"{slug}: manual from {repo}@{sha[:7]}")


def sync_releases(repo, slug, md):
    """Pre-release games have no manual yet, but their betas and alphas are news, so every game with a repo syncs."""
    releases = []
    for r in json.loads(get(f"https://api.github.com/repos/{OWNER}/{repo}/releases?per_page=100")):
        if r["draft"]:
            continue
        notes = absolutize(md.render(r["body"] or "", {}), repo, r["tag_name"], set())
        # Release notes sit under the release's own heading, so drop their anchors and step their headings down.
        notes = re.sub(r'<h[1-6] id="[^"]*">', lambda m: m.group(0)[:3] + ">", notes)
        notes = re.sub(r"<(/?)h([1-6])>", lambda m: f"<{m.group(1)}h{min(int(m.group(2)) + 2, 6)}>", notes)
        releases.append({"tag": r["tag_name"], "name": r["name"] or r["tag_name"], "date": r["published_at"][:10],
                         "prerelease": r["prerelease"], "url": r["html_url"],
                         "assets": sorted(a["name"] for a in r.get("assets", [])), "notes": notes})
    releases.sort(key=lambda r: r["date"], reverse=True)
    (DATA / "releases").mkdir(exist_ok=True)
    (DATA / "releases" / f"{slug}.json").write_text(json.dumps(releases, indent=2, ensure_ascii=False) + "\n",
                                                    encoding="utf-8")
    print(f"{slug}: {len(releases)} releases")


def main():
    games = json.loads((DATA / "games.json").read_text(encoding="utf-8"))["games"]
    only = set(sys.argv[1:])
    md = renderer()
    for game in games:
        if game.get("repo") and (not only or game["slug"] in only):
            sync(game, md)


if __name__ == "__main__":
    main()
