"""Regenerate the profile README's repository cards and "Latest work" list.

Reads profile.json, fetches your public repositories from the GitHub API, then:
  * writes one SVG card per featured repo to assets/cards/<repo>.svg
  * rewrites the blocks between the FEATURED and LATEST marker comments in README.md

Standard library only. Usage:
  python scripts/build.py                 # live data (username from profile.json or $GITHUB_REPOSITORY_OWNER)
  python scripts/build.py --user octocat  # override the username
  python scripts/build.py --offline       # placeholder data, no network (for previewing the design)

In GitHub Actions, $GITHUB_TOKEN is used automatically for a higher API rate limit.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import textwrap
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
CARDS = ROOT / "assets" / "cards"
CONFIG = ROOT / "profile.json"

# Vector colors, cycled across cards (same palette as the portfolio site).
ACCENTS = ["#5eead4", "#fb7185", "#fcd34d", "#a78bfa", "#7dd3fc", "#bef264"]

# A few common GitHub language colors; anything else falls back to grey.
LANG_COLORS = {
    "Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Java": "#b07219",
    "C++": "#f34b7d", "C": "#555555", "C#": "#178600", "Go": "#00ADD8", "Rust": "#dea584",
    "Swift": "#F05138", "Kotlin": "#A97BFF", "HTML": "#e34c26", "CSS": "#663399",
    "Jupyter Notebook": "#DA5B0B", "Shell": "#89e051", "R": "#198CE7", "MATLAB": "#e16737",
}


# --------------------------------------------------------------------------- data


def fetch_repos(user: str) -> list[dict]:
    url = f"https://api.github.com/users/{user}/repos?per_page=100&sort=pushed&type=owner"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-build"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def sample_repos() -> list[dict]:
    """Placeholder repos for --offline previews. Not real data."""
    now = datetime.now(timezone.utc)
    names = ["project-one", "project-two", "project-three", "project-four", "project-five", "project-six"]
    langs = ["Python", "TypeScript", "C++", "Jupyter Notebook", "JavaScript", "Rust"]
    out = []
    for i, (name, lang) in enumerate(zip(names, langs)):
        pushed = now.replace(microsecond=0).timestamp() - (i * 3 + 1) * 86400
        out.append({
            "name": name,
            "html_url": f"https://github.com/your-username/{name}",
            "description": "[Placeholder] One sentence about what this project does and why it's interesting.",
            "language": lang,
            "stargazers_count": 0,
            "fork": False,
            "archived": False,
            "pushed_at": datetime.fromtimestamp(pushed, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        })
    return out


def days_ago(iso: str) -> str:
    then = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    d = (datetime.now(timezone.utc) - then).days
    if d <= 0:
        return "pushed today"
    if d == 1:
        return "pushed yesterday"
    if d < 60:
        return f"pushed {d} days ago"
    return f"pushed {d // 30} months ago"


# --------------------------------------------------------------------------- SVG card


def card_svg(repo: dict, accent: str) -> str:
    name = escape(repo["name"])
    desc = repo.get("description") or "No description yet."
    lines = textwrap.wrap(desc, width=52)[:2]
    if len(textwrap.wrap(desc, width=52)) > 2:
        lines[-1] = lines[-1].rstrip(".,;: ") + "…"
    desc_svg = "".join(
        f'<text x="24" y="{74 + i * 20}" class="ui" font-size="13.5" fill="#9aa4b8">{escape(line)}</text>' for i, line in enumerate(lines)
    )
    lang = repo.get("language") or "—"
    lang_color = LANG_COLORS.get(lang, "#8b949e")

    # Optional role badge after the name (e.g. "Founder"); width estimated from character counts.
    badge_svg = ""
    if repo.get("role"):
        role = escape(repo["role"])
        bx = 24 + len(repo["name"]) * 11.5 + 12
        bw = len(repo["role"]) * 7.2 + 18
        badge_svg = (
            f'<rect x="{bx:.1f}" y="25" width="{bw:.1f}" height="22" rx="11" fill="#a78bfa" fill-opacity="0.12" '
            f'stroke="#a78bfa" stroke-opacity="0.6"/>'
            f'<text x="{bx + bw / 2:.1f}" y="40" text-anchor="middle" class="mono" font-size="11.5" fill="#a78bfa">{role}</text>'
        )

    # Footer: language · stars · last push for public repos; a lock + note for private projects.
    if repo.get("private_note"):
        lock_x = 416 - len(repo["private_note"]) * 5.9 - 17  # sits just left of the right-aligned note
        footer_svg = (
            f'<circle cx="30" cy="127" r="5" fill="{lang_color}"/>'
            f'<text x="42" y="131" class="ui" font-size="12.5" fill="#9aa4b8">{escape(lang)}</text>'
            f'<g transform="translate({lock_x:.1f} 120)" fill="none" stroke="#7fb2ff" stroke-width="1.6">'
            '<rect x="0.5" y="5.5" width="10" height="7.5" rx="1.5"/><path d="M2.8 5.5V3.7a2.7 2.7 0 0 1 5.4 0v1.8"/></g>'
            f'<text x="416" y="131" text-anchor="end" class="ui" font-size="12.5" fill="#7fb2ff">{escape(repo["private_note"])}</text>'
        )
    else:
        stars = repo.get("stargazers_count", 0)
        pushed = days_ago(repo["pushed_at"])
        footer_svg = (
            f'<circle cx="30" cy="127" r="5" fill="{lang_color}"/>'
            f'<text x="42" y="131" class="ui" font-size="12.5" fill="#9aa4b8">{escape(lang)}</text>'
            f'<text x="{56 + len(lang) * 7}" y="131" class="ui" font-size="12.5" fill="#9aa4b8">★ {stars}</text>'
            f'<text x="416" y="131" text-anchor="end" class="ui" font-size="12.5" fill="#5e6b82">{escape(pushed)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="150" viewBox="0 0 440 150" role="img" aria-label="{name}">
  <style>
    .ui {{ font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }}
    .name {{ font-family: "CMU Serif", "Latin Modern Roman", Georgia, serif; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    .tip {{ transform-origin: 382px 66px; animation: breathe 4s ease-in-out infinite; }}
    @keyframes breathe {{ 0%, 100% {{ opacity: .75; }} 50% {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ .tip {{ animation: none; }} }}
  </style>
  <defs>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse" x="352" y="96">
      <path d="M22 0H0V22" fill="none" stroke="#16263f" stroke-width="1"/>
    </pattern>
    <linearGradient id="fade" x1="0" x2="1">
      <stop offset="0.55" stop-color="#0d1018"/>
      <stop offset="0.8" stop-color="#0d1018" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="c"><rect width="440" height="150" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="440" height="150" fill="#0d1018"/>
    <rect width="440" height="150" fill="url(#grid)"/>
    <rect width="440" height="150" fill="url(#fade)"/>
    <!-- a little vector motif in the card's accent color -->
    <g class="tip" filter="url(#glow)">
      <line x1="352" y1="96" x2="404" y2="44" stroke="{accent}" stroke-width="3" stroke-linecap="round"/>
      <path d="M412 36 L397 41 L407 51 Z" fill="{accent}"/>
    </g>
    <circle cx="352" cy="96" r="3" fill="#e8ecf4"/>
    <rect x="0" y="0" width="4" height="150" fill="{accent}"/>
  </g>
  <text x="24" y="42" class="name" font-size="22" fill="#e8ecf4">{name}</text>
  {badge_svg}
  {desc_svg}
  {footer_svg}
  <rect x="0.5" y="0.5" width="439" height="149" rx="14" fill="none" stroke="#1c2536"/>
</svg>
"""


# --------------------------------------------------------------------------- README blocks


def replace_block(text: str, tag: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- {tag}:START -->)(.*?)(<!-- {tag}:END -->)", re.S)
    if not pattern.search(text):
        sys.exit(f"README.md is missing the <!-- {tag}:START --> / <!-- {tag}:END --> markers.")
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def featured_block(repos: list[dict]) -> str:
    cells = []
    for repo in repos:
        cells.append(
            f'<a href="{escape(repo["html_url"])}"><img src="assets/cards/{escape(repo["name"])}.svg" '
            f'width="49%" alt="{escape(repo["name"])}"></a>'
        )
    return '<p align="center">\n' + "\n".join(cells) + "\n</p>"


def latest_block(repos: list[dict]) -> str:
    rows = []
    for repo in repos:
        lang = f" · {repo['language']}" if repo.get("language") else ""
        desc = repo.get("description") or ""
        if len(desc) > 120:
            desc = desc[:118].rsplit(" ", 1)[0].rstrip(".,;: ") + "…"
        line = f"- **[{repo['name']}]({repo['html_url']})**{lang} · {days_ago(repo['pushed_at'])}"
        if desc:
            line += f"  \n  <sub>{escape(desc, quote=False)}</sub>"
        rows.append(line)
    return "\n".join(rows)


# --------------------------------------------------------------------------- main


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", help="GitHub username (overrides profile.json)")
    parser.add_argument("--offline", action="store_true", help="use placeholder data, no network")
    args = parser.parse_args()

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    user = args.user or config.get("username") or os.environ.get("GITHUB_REPOSITORY_OWNER", "")

    if args.offline:
        repos = sample_repos()
    else:
        if not user:
            sys.exit("Set your username in profile.json (or pass --user, or run with --offline).")
        repos = fetch_repos(user)

    exclude = {n.lower() for n in config.get("exclude", [])} | {user.lower()}  # skip the profile repo itself
    repos = [r for r in repos if not r.get("fork") and not r.get("archived") and r["name"].lower() not in exclude]

    # Optional per-repo description overrides from profile.json (keys are repo names, case-insensitive).
    overrides = {k.lower(): v for k, v in config.get("descriptions", {}).items()}
    for r in repos:
        if r["name"].lower() in overrides:
            r["description"] = overrides[r["name"].lower()]

    # Featured: the names you pin in profile.json, otherwise your most-starred repos.
    by_name = {r["name"].lower(): r for r in repos}
    wanted = [by_name[n.lower()] for n in config.get("featured", []) if n.lower() in by_name]
    if not wanted:
        wanted = sorted(repos, key=lambda r: (r.get("stargazers_count", 0), r["pushed_at"]), reverse=True)
    featured = wanted[: config.get("featured_count", 4)]

    # Private projects (no public repo to read) come from profile.json "manual" and are shown first.
    # Each: {"name", "description", "language", "role", "note", "href"}.
    manual = [
        {
            "name": m["name"],
            "description": m.get("description", ""),
            "language": m.get("language"),
            "role": m.get("role"),
            "private_note": m.get("note", "Private"),
            "html_url": m.get("href", ""),
        }
        for m in config.get("manual", [])
    ]
    featured = manual + featured

    latest = sorted(repos, key=lambda r: r["pushed_at"], reverse=True)[: config.get("latest_count", 5)]

    CARDS.mkdir(parents=True, exist_ok=True)
    keep = set()
    for i, repo in enumerate(featured):
        path = CARDS / f"{repo['name']}.svg"
        path.write_text(card_svg(repo, ACCENTS[i % len(ACCENTS)]), encoding="utf-8")
        keep.add(path.name)
    for old in CARDS.glob("*.svg"):  # remove cards for repos no longer featured
        if old.name not in keep:
            old.unlink()

    text = README.read_text(encoding="utf-8")
    text = replace_block(text, "FEATURED", featured_block(featured))
    text = replace_block(text, "LATEST", latest_block(latest))
    README.write_text(text, encoding="utf-8")

    print(f"Wrote {len(featured)} cards and {len(latest)} latest-work rows" + (" (offline placeholders)" if args.offline else f" for {user}"))


if __name__ == "__main__":
    main()
