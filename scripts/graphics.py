"""Draws the profile graphics as animated SVGs. Needs only Python, no packages.

  python scripts/graphics.py header   -> assets/header-{dark,light}.svg
  python scripts/graphics.py stats    -> dist/stats-{dark,light}.svg

"stats" is run by GitHub Actions, which supplies GITHUB_TOKEN and GITHUB_USER.
"header" only needs running again if you change FIRST_LINE, SECOND_LINE or THEMES.
"""
import json
import os
import random
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

FIRST_LINE = "SHASHWAT"
SECOND_LINE = "SRIVASTAVA"

# "levels" runs from an empty square to the busiest one, like GitHub's own graph.
THEMES = {
    "dark": {
        "levels": ["#161b22", "#4d2f0c", "#8f5210", "#e08a16", "#ffb938"],
        "flash": "#fff1cf", "snake": "#3dd6c6", "text": "#e6edf3", "muted": "#9198a1",
    },
    "light": {
        "levels": ["#ebedf0", "#ffdf9e", "#fbb03b", "#dd7a00", "#b85c00"],
        "flash": "#ffc65c", "snake": "#0b7f78", "text": "#1f2328", "muted": "#59636e",
    },
}

WIDTH = 845
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

# Pixel letters, seven rows each, top to bottom.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01110",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "111 010 010 010 010 010 111",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "010 110 010 010 010 010 111",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "01110 10001 00001 00110 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    ",": "00 00 00 00 00 01 10",
    " ": "00 00 00 00 00 00 00",
}


def pixels(text):
    """Return the (column, row) of every lit square in text, and its width."""
    lit, x = [], 0
    for ch in text:
        rows = FONT[ch].split()
        lit += [(x + c, r) for r, row in enumerate(rows) for c, bit in enumerate(row) if bit == "1"]
        x += len(rows[0]) + 1
    return lit, max(x - 1, 0)


def base_css(t):
    lv = t["levels"]
    return (
        "".join(f".l{i}{{fill:{c};--c:{c}}}" for i, c in enumerate(lv))
        + f"""
.lit{{animation:on .6s ease-out backwards,glow 9s ease-in-out infinite;
animation-delay:calc(var(--i)*22ms),calc(2.5s + var(--i)*22ms)}}
@keyframes on{{0%{{fill:{lv[0]}}}55%{{fill:{t['flash']}}}100%{{fill:var(--c)}}}}
@keyframes glow{{0%,9%,100%{{fill:var(--c)}}4%{{fill:{t['flash']}}}}}
text{{font-family:{SANS};fill:{t['muted']}}}
"""
    )


REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(height, title, css, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><style>{css}{REDUCED}</style>{body}</svg>\n"
    )


# ---------------------------------------------------------------- header

def header(t):
    rng = random.Random(7)  # fixed, so the pattern is the same on every run
    pitch, size, cols, rows = 13, 10, 65, 20
    lit = {}
    width = max(pixels(FIRST_LINE)[1], pixels(SECOND_LINE)[1])
    left = (cols - width) // 2
    if left < 2:
        sys.exit("That name is too long for the header grid (about 10 letters per line).")
    for text, top in ((FIRST_LINE, 2), (SECOND_LINE, 11)):
        for x, y in pixels(text)[0]:
            lit[(left + x, top + y)] = 4 if rng.random() < 0.68 else 3

    out = [
        f'<defs><pattern id="g" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<rect class="l0" width="{size}" height="{size}" rx="2"/></pattern></defs>'
        f'<rect width="{cols * pitch}" height="{rows * pitch}" fill="url(#g)"/>'
    ]

    # Quiet squares that fade in and out behind the name.
    def near_name(x, y):
        return any((x + dx, y + dy) in lit for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    free = [(x, y) for x in range(2, cols - 2) for y in range(1, rows - 1) if not near_name(x, y)]
    for x, y in rng.sample(free, min(70, len(free))):
        dur = rng.uniform(4, 9)
        out.append(
            f'<rect class="l1 idle" x="{x * pitch}" y="{y * pitch}" width="{size}" height="{size}" '
            f'rx="2" style="animation-duration:{dur:.1f}s;animation-delay:-{rng.uniform(0, dur):.1f}s"/>'
        )

    for (x, y), level in sorted(lit.items()):
        out.append(
            f'<rect class="l{level} lit" x="{x * pitch}" y="{y * pitch}" width="{size}" height="{size}" '
            f'rx="2" style="--i:{x + y}"/>'
        )

    # The snake laps the border and eats the squares it meets.
    w, h = cols - 1, rows - 1
    lap = 2 * (w + h)
    seconds = 28
    css = base_css(t) + (
        ".idle{animation:idle 6s ease-in-out infinite}"
        "@keyframes idle{0%,100%{opacity:0}50%{opacity:1}}"
        f".s{{fill:{t['snake']};animation:lap {seconds}s linear infinite}}"
        "@keyframes lap{0%{transform:translate(0,0)}"
        f"{w / lap:.3%}{{transform:translate({w * pitch}px,0)}}"
        f"{(w + h) / lap:.3%}{{transform:translate({w * pitch}px,{h * pitch}px)}}"
        f"{(2 * w + h) / lap:.3%}{{transform:translate(0,{h * pitch}px)}}"
        "100%{transform:translate(0,0)}}"
    )

    def on_border(step):
        if step <= w:
            return step, 0
        if step <= w + h:
            return w, step - w
        if step <= 2 * w + h:
            return 2 * w + h - step, h
        return 0, lap - step

    for n, step in enumerate((22, 47, 72, 101, 128, 153)):
        x, y = on_border(step)
        eaten, back = step / lap * 100, (step - 14) / lap * 100
        css += (
            f"@keyframes f{n}{{0%,{back - 4:.2f}%{{opacity:0}}{back:.2f}%,{eaten - .3:.2f}%{{opacity:1}}"
            f"{eaten:.2f}%,100%{{opacity:0}}}}.f{n}{{animation:f{n} {seconds}s linear infinite}}"
        )
        out.append(f'<rect class="l4 f{n}" x="{x * pitch}" y="{y * pitch}" width="{size}" height="{size}" rx="2"/>')

    length = 7
    for k in reversed(range(length)):
        s = 12 - k * 0.8
        off = (size - s) / 2
        delay = k * 0.9 * seconds / lap - seconds
        out.append(
            f'<rect class="s" x="{off:.1f}" y="{off:.1f}" width="{s:.1f}" height="{s:.1f}" rx="3" '
            f'style="animation-delay:{delay:.2f}s" transform="translate({(length - k) * pitch} 0)"/>'
        )

    return svg(rows * pitch, f"{FIRST_LINE} {SECOND_LINE}".title(), css, "".join(out))


# ---------------------------------------------------------------- stats

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def fetch(login, token):
    user, repos, after = None, [], None
    while True:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": QUERY, "variables": {"login": login, "after": after}}).encode(),
            headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                     "User-Agent": "profile-readme"},
        )
        with urllib.request.urlopen(req, timeout=30) as res:
            reply = json.load(res)
        if reply.get("errors") or not (reply.get("data") or {}).get("user"):
            sys.exit(f"GitHub could not answer the stats query: {reply.get('errors')}")
        page = reply["data"]["user"]
        user = user or page
        repos += page["repositories"]["nodes"]
        info = page["repositories"]["pageInfo"]
        if not info["hasNextPage"]:
            return summarise(user, repos)
        after = info["endCursor"]


def streaks(days):
    """Current and longest run of active days. A quiet today doesn't end the current run."""
    longest = run = 0
    for n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    past = days[:-1] if days and not days[-1] else days
    current = 0
    for n in reversed(past):
        if not n:
            break
        current += 1
    return current, longest


def summarise(user, repos):
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]
    weeks = [w["contributionDays"] for w in calendar["weeks"]]
    current, longest = streaks([d["contributionCount"] for w in weeks for d in w])
    langs = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            entry = langs.setdefault(edge["node"]["name"], [0, edge["node"]["color"] or "#8b949e"])
            entry[0] += edge["size"]
    return {
        "total": calendar["totalContributions"],
        "weeks": [(w[0]["date"], sum(d["contributionCount"] for d in w)) for w in weeks if w],
        "figures": [
            (current, "Day streak"),
            (longest, "Best streak"),
            (contrib["totalCommitContributions"], "Commits"),
            (user["pullRequests"]["totalCount"], "Pull requests"),
            (sum(r["stargazerCount"] for r in repos), "Stars"),
            (user["followers"]["totalCount"], "Followers"),
        ],
        "langs": sorted(((n, s, c) for n, (s, c) in langs.items()), key=lambda x: -x[1]),
    }


def number(value, x, y, pitch, level=4):
    size = pitch * 0.78
    return "".join(
        f'<rect class="l{level} lit" x="{x + c * pitch:.1f}" y="{y + r * pitch:.1f}" width="{size:.1f}" '
        f'height="{size:.1f}" rx="{size * .2:.1f}" style="--i:{c + r}"/>'
        for c, r in pixels(value)[0]
    )


def share_squares(langs, count):
    """Split count squares between languages in proportion, always adding up exactly."""
    total = sum(s for _, s, _ in langs)
    exact = [s / total * count for _, s, _ in langs]
    got = [int(e) for e in exact]
    for i in sorted(range(len(langs)), key=lambda i: got[i] - exact[i])[: count - sum(got)]:
        got[i] += 1
    return got


def stats(t, data):
    out = []

    # Yearly total, in the same squares as the header.
    text = f"{data['total']:,}"
    pitch = min(11, 270 / max(pixels(text)[1], 1))
    out.append(number(text, 0, 88 - 7 * pitch, pitch))
    out.append('<text x="0" y="118" font-size="17">contributions in the last year</text>')

    # One column of squares per week.
    tall, wp = 8, 10
    weeks = data["weeks"][-53:]
    left = WIDTH - len(weeks) * wp + 2
    per = max(1, -(-max((n for _, n in weeks), default=0) // tall))
    month = None
    last_label = -99
    for i, (date, n) in enumerate(weeks):
        x = left + i * wp
        high = -(-n // per)
        for r in range(tall):
            y = 88 - (r + 1) * wp
            if r < high:
                level = min(4, 2 + r * 3 // tall)
                out.append(f'<rect class="l{level} lit" x="{x}" y="{y}" width="8" height="8" rx="1.6" style="--i:{i + r}"/>')
            else:
                out.append(f'<rect class="l0" x="{x}" y="{y}" width="8" height="8" rx="1.6"/>')
        d = datetime.strptime(date, "%Y-%m-%d")
        if d.month != month:
            if month is not None and i - last_label >= 8 and i <= len(weeks) - 3:
                out.append(f'<text x="{x}" y="118" font-size="15">{d:%b}</text>')
                last_label = i
            month = d.month

    # Six smaller figures.
    step = WIDTH / 6
    for i, (value, label) in enumerate(data["figures"]):
        text = f"{value:,}"
        p = min(5, (step - 18) / max(pixels(text)[1], 1))
        out.append(number(text, i * step, 197 - 7 * p, p, 3))
        out.append(f'<text x="{i * step:.1f}" y="222" font-size="17">{label}</text>')

    # Languages: one row of squares, shared out by bytes of code.
    height = 330
    if data["langs"]:
        top = data["langs"][:5]
        rest = sum(s for _, s, _ in data["langs"][5:])
        if rest:
            top = top + [("Other", rest, t["muted"])]
        total = sum(s for _, s, _ in top)
        i = 0
        for (_, _, colour), count in zip(top, share_squares(top, 65)):
            for _ in range(count):
                out.append(
                    f'<rect class="lang" fill="{escape(colour)}" x="{i * 13}" y="262" width="10" height="18" rx="2" '
                    f'style="--i:{i}"/>'
                )
                i += 1
        x, y = 0, 311
        for name, size, colour in top:
            label = f"{name} {size / total:.0%}" if size / total >= 0.01 else f"{name} <1%"
            wide = 17 + len(label) * 8.6
            if x + wide > WIDTH:
                x, y, height = 0, y + 26, height + 26
            out.append(f'<rect x="{x:.0f}" y="{y - 11}" width="11" height="11" rx="2" fill="{escape(colour)}"/>')
            out.append(f'<text x="{x + 17:.0f}" y="{y}" font-size="16">{escape(label)}</text>')
            x += wide + 14
    else:
        height = 236

    css = base_css(t) + (
        ".lang{animation:wave 9s ease-in-out infinite;animation-delay:calc(var(--i)*22ms)}"
        "@keyframes wave{0%,8%,100%{transform:translateY(0)}4%{transform:translateY(-5px)}}"
    )
    title = f"{data['total']:,} contributions in the last year. " + ", ".join(
        f"{label}: {value:,}" for value, label in data["figures"]
    )
    return svg(height, title, css, "".join(out))


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    root = Path(__file__).resolve().parent.parent
    if what == "header":
        folder, draw = root / "assets", header
    elif what == "stats":
        login, token = os.environ.get("GITHUB_USER"), os.environ.get("GITHUB_TOKEN")
        if not (login and token):
            sys.exit("stats needs GITHUB_USER and GITHUB_TOKEN. GitHub Actions sets both for you.")
        data = fetch(login, token)
        folder, draw = root / "dist", lambda t: stats(t, data)
    else:
        sys.exit(__doc__)
    folder.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        path = folder / f"{what}-{name}.svg"
        path.write_text(draw(theme), encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(root))


if __name__ == "__main__":
    main()
