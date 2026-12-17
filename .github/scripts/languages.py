"""Build top-languages.svg: every language used across all repos you own (private included).

Only language totals are written to the image and the log; repository names are never printed.
Languages are laid out in exactly 2 rows; new languages are added on the right.
"""
import json
import os
import urllib.request

IGNORED = {"HTML", "CSS", "SCSS", "Less", "Dockerfile", "Shell", "Makefile", "Batchfile", "PowerShell"}
MIN_PCT = 0.1  # hide languages below 0.1% (they would show as 0.0%)
OUT = "top-languages.svg"

COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Go": "#00ADD8", "Python": "#3fb950",
    "Astro": "#ff5a03", "Java": "#b07219", "C#": "#178600", "C++": "#f34b7d", "C": "#555555",
    "Rust": "#dea584", "PHP": "#4F5D95", "Ruby": "#701516", "Kotlin": "#A97BFF", "Swift": "#F05138",
    "Dart": "#00B4AB", "Vue": "#41b883", "Svelte": "#ff3e00", "MDX": "#fcb32c", "Lua": "#000080",
    "Objective-C": "#438eff", "Elixir": "#6e4a7e", "Scala": "#c22d40", "Haskell": "#5e5086",
    "Nix": "#7e7eff", "HCL": "#844FBA", "Jupyter Notebook": "#DA5B0B", "Assembly": "#6E4C13",
}
FALLBACK = "#8b949e"


def get(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def collect_totals():
    token = os.environ["GH_TOKEN"]
    totals, count, page = {}, 0, 1
    while True:
        batch = get(f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}", token)
        if not batch:
            break
        for repo in batch:
            if repo.get("fork"):
                continue
            count += 1
            for lang, size in get(repo["languages_url"], token).items():
                if lang not in IGNORED:
                    totals[lang] = totals.get(lang, 0) + size
        page += 1
    print(f"Repositories analysed: {count}")
    return totals


def text_width(s):
    # rough width of 12px system font: ~6.6px per character
    return len(s) * 6.6


def render(totals):
    total = sum(totals.values())
    items = sorted(((n, s / total * 100) for n, s in totals.items()), key=lambda kv: kv[1], reverse=True) if total else []
    items = [(n, p) for n, p in items if p >= MIN_PCT]
    for name, pct in items:
        print(f"{name}: {pct:.1f}%")

    PAD = 20
    BAR_Y, BAR_H = 10, 10
    LINE_H, GAP = 22, 28
    ROWS = 2

    # legend: always 2 rows; item i goes to row i % 2, column i // 2,
    # so each new language adds to the right instead of making the list taller
    cols = (len(items) + ROWS - 1) // ROWS
    col_w = []
    for c in range(cols):
        labels = [f"{n} {p:.1f}%" for n, p in items[c * ROWS:(c + 1) * ROWS]]
        col_w.append(16 + max(text_width(s) for s in labels))
    positions, x = [], PAD
    for c in range(cols):
        for r in range(ROWS):
            i = c * ROWS + r
            if i < len(items):
                positions.append((items[i][0], items[i][1], x, r))
        x += col_w[c] + GAP
    W = max(460, int(x - GAP + PAD))
    inner = W - 2 * PAD
    rows_used = min(ROWS, len(items))
    H = BAR_Y + BAR_H + 26 + max(rows_used - 1, 0) * LINE_H + 12

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:#8b949e;font-size:12px}</style>',
        f'<clipPath id="r"><rect x="{PAD}" y="{BAR_Y}" width="{inner}" height="{BAR_H}" rx="5"/></clipPath>',
        '<g clip-path="url(#r)">',
    ]
    bx = PAD
    for name, pct in items:
        w = inner * pct / 100
        parts.append(f'<rect x="{bx:.2f}" y="{BAR_Y}" width="{w + 0.5:.2f}" height="{BAR_H}" fill="{COLORS.get(name, FALLBACK)}"/>')
        bx += w
    parts.append("</g>")
    for name, pct, lx, ln in positions:
        cy = BAR_Y + BAR_H + 26 + ln * LINE_H
        parts.append(f'<circle cx="{lx + 5:.1f}" cy="{cy - 4}" r="5" fill="{COLORS.get(name, FALLBACK)}"/>')
        parts.append(f'<text x="{lx + 16:.1f}" y="{cy}">{name} <tspan opacity="0.75">{pct:.1f}%</tspan></text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    sample = os.environ.get("SAMPLE_TOTALS")
    totals = json.loads(sample) if sample else collect_totals()
    with open(OUT, "w") as f:
        f.write(render(totals))
