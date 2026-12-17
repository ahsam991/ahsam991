"""Build animated trophy cards (dark and light SVG) from public GitHub stats.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. Usage:
    python scripts/trophies.py <username> <output_dir>
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API = "https://api.github.com"


def get(path):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-trophies",
        **({"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]} if os.environ.get("GITHUB_TOKEN") else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def stats(user):
    u = get(f"/users/{user}")
    stars, page = 0, 1
    while True:
        repos = get(f"/users/{user}/repos?per_page=100&type=owner&page={page}")
        stars += sum(r["stargazers_count"] for r in repos if not r["fork"])
        if len(repos) < 100:
            break
        page += 1
    created = datetime.fromisoformat(u["created_at"].replace("Z", "+00:00"))
    years = (datetime.now(timezone.utc) - created).days // 365
    return {
        "Commits": get(f"/search/commits?q=author:{user}")["total_count"],
        "Pull requests": get(f"/search/issues?q=author:{user}+type:pr")["total_count"],
        "Repositories": u["public_repos"],
        "Stars": stars,
        "Followers": u["followers"],
        "Years on GitHub": years,
    }


# value needed for rank B, A, S
THRESHOLDS = {
    "Commits": (100, 500, 1500),
    "Pull requests": (10, 30, 100),
    "Repositories": (10, 25, 50),
    "Stars": (10, 50, 200),
    "Followers": (10, 50, 200),
    "Years on GitHub": (2, 4, 8),
}

THEMES = {
    "dark": dict(card="#14121f", edge="#2a2440", ink="#ede9fe", sub="#a1a1aa", acc="#a78bfa", hi="#f5d0fe", lo="#4c1d95"),
    "light": dict(card="#ffffff", edge="#e9e3ff", ink="#1e1b2e", sub="#71717a", acc="#7c3aed", hi="#c084fc", lo="#ddd6fe"),
}


def rank(name, value):
    b, a, s = THRESHOLDS[name]
    return "S" if value >= s else "A" if value >= a else "B" if value >= b else "C"


def fmt(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def svg(data, t):
    w, h, gap = 132, 168, 12
    width = len(data) * w + (len(data) - 1) * gap
    cards = []
    for i, (name, value) in enumerate(data.items()):
        r = rank(name, value)
        x = i * (w + gap)
        fill = t["hi"] if r == "S" else t["acc"]
        cards.append(f'''
  <g class="card" style="animation-delay:{i * 0.12:.2f}s" transform="translate({x} 0)">
    <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{t['card']}" stroke="{t['edge']}"/>
    <g transform="translate({w / 2} 52)">
      <circle r="30" fill="{t['lo']}" opacity=".35"/>
      <path d="M-14 -20h28v12a14 14 0 0 1-28 0z" fill="{fill}"/>
      <path d="M-14 -16h-6a6 6 0 0 0 6 12M14 -16h6a6 6 0 0 1-6 12" fill="none" stroke="{fill}" stroke-width="3"/>
      <rect x="-3" y="5" width="6" height="8" fill="{fill}"/>
      <rect x="-11" y="13" width="22" height="5" rx="2" fill="{fill}"/>
      <rect class="shine" x="-18" y="-22" width="6" height="42" fill="#fff" opacity="0" transform="skewX(-20)"/>
      <text y="-4" text-anchor="middle" class="r" fill="{t['card']}">{r}</text>
    </g>
    <text x="{w / 2}" y="116" text-anchor="middle" class="v" fill="{t['ink']}">{fmt(value)}</text>
    <text x="{w / 2}" y="140" text-anchor="middle" class="l" fill="{t['sub']}">{name}</text>
  </g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" role="img" aria-label="GitHub trophies">
<style>
  text{{font-family:ui-sans-serif,-apple-system,"Segoe UI",Inter,Helvetica,Arial,sans-serif}}
  .r{{font-size:15px;font-weight:800}}
  .v{{font-size:22px;font-weight:600}}
  .l{{font-size:12px}}
  .card{{opacity:0;animation:up .7s cubic-bezier(.2,.7,.2,1) forwards}}
  .shine{{animation:shine 4s 1.2s ease-in-out infinite}}
  @keyframes up{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1}}}}
  @keyframes shine{{0%{{opacity:0;transform:skewX(-20deg) translateX(0)}}10%{{opacity:.55}}25%{{opacity:0;transform:skewX(-20deg) translateX(40px)}}100%{{opacity:0}}}}
  @media (prefers-reduced-motion:reduce){{.card,.shine{{animation:none;opacity:1}}.shine{{opacity:0}}}}
</style>{''.join(cards)}
</svg>'''


def main():
    user, out = sys.argv[1], sys.argv[2]
    data = json.loads(os.environ["TROPHY_MOCK"]) if os.environ.get("TROPHY_MOCK") else stats(user)
    os.makedirs(out, exist_ok=True)
    for name, t in THEMES.items():
        with open(os.path.join(out, f"trophies-{name}.svg"), "w") as f:
            f.write(svg(data, t))
    print(json.dumps(data))


if __name__ == "__main__":
    main()
