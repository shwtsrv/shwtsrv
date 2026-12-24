"""Draws the profile graphics as animated SVGs. Needs only Python, no packages.

  python scripts/graphics.py header   -> assets/{header,title-stats,title-snake}-{dark,light}.svg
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
        "flash": "#fff1cf", "snake": "#3dd6c6", "muted": "#9198a1",
        "scene": {
            "sky": ["#6b3a12", "#3a2511", "#211d1a", "#161b22"],
            "sun": ["#fff1cf", "#ffdc8a", "#ffb938", "#f08c1a"],
            "hills": ["#2c5f58", "#1b3f3c"],
            "water": ["#10293a", "#143246", "#0e2331"],
            "name": "#ffc24d", "flash": "#fff1cf", "star": "#c9d6e2", "ripple": "#3b7590", "eye": "#0d1117",
        },
    },
    "light": {
        "levels": ["#ebedf0", "#ffdf9e", "#fbb03b", "#dd7a00", "#b85c00"],
        "flash": "#ffc65c", "snake": "#0b7f78", "muted": "#59636e",
        "scene": {
            "sky": ["#ffd58a", "#ffe6b8", "#f6eedf", "#ebedf0"],
            "sun": ["#fff3d1", "#ffd566", "#ffb52e", "#f59311"],
            "hills": ["#9fd0c0", "#5fa899"],
            "water": ["#c2e0ee", "#d2e9f3", "#b3d7e8"],
            "name": "#a84e00", "flash": "#f08c00", "star": "#ffd98f", "ripple": "#8bbfd8", "eye": "#ffffff",
        },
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

PITCH = 13  # one square plus its gap
COLS = 65


def squares(cells, cls, style=""):
    """Many same-coloured squares as one light path, coloured through CSS "color"."""
    d = "".join(f"M{x * PITCH + 1} {y * PITCH + 1}h8v8h-8z" for x, y in sorted(cells))
    return f'<path class="q {cls}" style="{style}" d="{d}"/>' if d else ""


def mix(a, b, amount):
    """Blend two #rrggbb colours."""
    pairs = zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))
    return "#" + "".join(f"{round(p + (q - p) * amount):02x}" for p, q in pairs)


SQUARE_CSS = ".q{fill:currentColor;stroke:currentColor;stroke-width:2;stroke-linejoin:round}"


def header(t):
    """Name in the sky, sun on the horizon, snake in the water. All of it on one grid."""
    rng = random.Random(11)  # fixed, so the scene is the same on every run
    sc = t["scene"]
    horizon, rows, sun_x, sun_r = 30, 36, 32, 8

    letters = set()
    width = max(pixels(FIRST_LINE)[1], pixels(SECOND_LINE)[1])
    left = (COLS - width) // 2
    if left < 1:
        sys.exit("That name is too long for the header grid (about 10 letters per line).")
    for text, top in ((FIRST_LINE, 2), (SECOND_LINE, 11)):
        letters |= {(left + x, top + y) for x, y in pixels(text)[0]}

    def far(x, y):
        return ((x - sun_x) ** 2 + (y - horizon) ** 2) ** 0.5

    def ring(x, y):
        return int(far(x, y) / 1.5)

    # Two ridges of hills, leaving a gap for the sun.
    def bump(x, middle, spread, high):
        return high * 2.718 ** -(((x - middle) / spread) ** 2)

    def fill_to(height):
        return {(x, y) for x in range(COLS) for y in range(horizon - round(height(x)), horizon)}

    back = fill_to(lambda x: bump(x, 9, 8, 7) + bump(x, 53, 9, 8))
    front = fill_to(lambda x: bump(x, 0, 11, 5) + bump(x, 19, 5, 2) + bump(x, 64, 8, 5) + bump(x, 45, 5, 2.4))
    for x in (3, 7, 14, 50, 57, 61):  # pine trees
        top = min(y for cx, y in front if cx == x) if any(cx == x for cx, _ in front) else horizon
        front |= {(x, top - 3), (x, top - 2), (x - 1, top - 1), (x, top - 1), (x + 1, top - 1)}
    disc = {(x, y) for x in range(COLS) for y in range(horizon) if far(x, y + 1) <= sun_r + 0.3}
    front -= disc
    back -= front | disc

    sky, name = {}, {}
    for x in range(COLS):
        for y in range(horizon):
            where = name if (x, y) in letters else sky
            where.setdefault(ring(x, y), set()).add((x, y))

    out = [f'<defs><clipPath id="up"><rect width="{COLS * PITCH}" height="{horizon * PITCH - 1}"/></clipPath></defs>']

    # Sky: glows near the sun, fades to an empty contribution graph.
    glow = sc["sky"]
    for r, cells in sorted(sky.items()):
        place = min(max(r - 5, 0) / 4.2, len(glow) - 1)
        i = min(int(place), len(glow) - 2)
        colour = mix(glow[i], glow[i + 1], place - i)
        out.append(squares(cells, "sky", f"--c:{colour};--h:{mix(colour, sc['sun'][2], .3)};--i:{r}"))

    def clear(x, y):
        return not any((x + dx, y + dy) in letters for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    high_sky = [(x, y) for x in range(COLS) for y in range(20) if clear(x, y) and ring(x, y) > 9]
    for cell in rng.sample(high_sky, 34):
        dur = rng.uniform(3, 7)
        out.append(squares([cell], "star", f"animation-duration:{dur:.1f}s;animation-delay:-{rng.uniform(0, dur):.1f}s"))

    for k in range(8):  # shooting star in the empty corner beside the first name
        out.append(squares([(63 - k, k)], "shoot", f"animation-delay:{4 + k * .06:.2f}s"))

    # Sun: rises in whole-square steps.
    bands = [set() for _ in sc["sun"]]
    for x, y in disc:
        bands[int(far(x, y + 1) / (sun_r + 0.4) * len(bands))].add((x, y))
    out.append('<g clip-path="url(#up)"><g class="rise">')
    for i, (cells, colour) in enumerate(zip(bands, sc["sun"])):
        out.append(squares(cells, "sun", f"--c:{colour};--h:{mix(colour, sc['sun'][0], .6)};--i:{i}"))
    out.append("</g></g>")

    out.append(squares(back, "", f"color:{sc['hills'][0]}"))
    out.append(squares(front, "", f"color:{sc['hills'][1]}"))

    for r, cells in sorted(name.items()):
        out.append(squares(cells, "name", f"--i:{r}"))

    # Water, with the sun's reflection sliding about in it.
    tones = [set() for _ in sc["water"]]
    for x in range(COLS):
        for y in range(horizon, rows):
            tones[rng.randrange(len(tones))].add((x, y))
    for cells, colour in zip(tones, sc["water"]):
        out.append(squares(cells, "", f"color:{colour}"))
    for k in range(rows - horizon):
        half = (8, 7, 8, 5, 6, 3)[k]
        cells = {(sun_x + dx, horizon + k) for dx in range(-half, half + 1) if k == 0 or rng.random() < 0.9 - k * 0.09}
        colour = sc["sun"][min(1 + k // 2, len(sc["sun"]) - 1)]
        out.append(squares(cells, "shine", f"color:{colour};animation-delay:-{k * 1.1:.1f}s;opacity:{1 - k * .1:.1f}"))
    for cell in rng.sample([(x, y) for x in range(COLS) for y in range(horizon, rows)], 26):
        dur = rng.uniform(2.5, 6)
        out.append(squares([cell], "ripple", f"animation-duration:{dur:.1f}s;animation-delay:-{rng.uniform(0, dur):.1f}s"))

    # The snake swims through in a zigzag: 4 squares along, 2 up or down.
    x, y, steps, path = -9, horizon + 2, 0, []
    path.append((0, x, y))
    while x < COLS + 9:
        x, steps = x + 4, steps + 4
        path.append((steps, x, y))
        y, steps = (horizon + 4 if y == horizon + 2 else horizon + 2), steps + 2
        path.append((steps, x, y))
    seconds = round(steps * 0.2)
    swim = "".join(f"{s / steps:.2%}{{transform:translate({px * PITCH}px,{py * PITCH}px)}}" for s, px, py in path)
    for k in reversed(range(8)):
        s = 12 - k * 0.7
        off = (10 - s) / 2
        eye = f'<rect x="7" y="2" width="2.4" height="2.4" rx="1.2" fill="{sc["eye"]}"/>' if k == 0 else ""
        out.append(
            f'<g class="swim" style="animation-delay:{k * .9 * seconds / steps - seconds * .13:.2f}s" '
            f'transform="translate({(20 - k) * PITCH} {(horizon + 4) * PITCH})">'
            f'<rect x="{off:.1f}" y="{off:.1f}" width="{s:.1f}" height="{s:.1f}" rx="3" fill="{t["snake"]}"/>{eye}</g>'
        )

    css = SQUARE_CSS + (
        ".sky,.sun,.name{color:var(--c)}"
        f".name{{--c:{sc['name']};--h:{sc['flash']}}}"
        # One wave of light leaves the sun and crosses the sky and the name together.
        ".sky,.sun{animation:pulse 8s ease-out infinite;animation-delay:calc(3s + var(--i)*110ms)}"
        ".name{animation:write .9s ease-out backwards,pulse 8s ease-out infinite;"
        "animation-delay:calc(.9s + var(--i)*70ms),calc(3s + var(--i)*110ms)}"
        "@keyframes pulse{0%,16%,100%{color:var(--c)}5%{color:var(--h)}}"
        "@keyframes write{0%{opacity:0}45%{opacity:1;color:var(--h)}100%{color:var(--c)}}"
        f".rise{{animation:rise 2.2s steps({sun_r + 1},end) backwards}}"
        f"@keyframes rise{{0%{{transform:translateY({(sun_r + 1) * PITCH}px)}}}}"
        f".star{{color:{sc['star']};animation:blink 5s ease-in-out infinite}}"
        f".ripple{{color:{sc['ripple']};animation:blink 4s ease-in-out infinite}}"
        "@keyframes blink{0%,100%{opacity:0}50%{opacity:.85}}"
        f".shoot{{color:{sc['flash']};opacity:0;animation:shoot 13s linear infinite}}"
        "@keyframes shoot{0%{opacity:0}1%{opacity:1}5%,100%{opacity:0}}"
        f".shine{{animation:slide 4.4s steps(1,end) infinite}}"
        f"@keyframes slide{{0%,100%{{transform:none}}25%{{transform:translateX({PITCH}px)}}"
        f"50%{{transform:none}}75%{{transform:translateX(-{PITCH}px)}}}}"
        f".swim{{animation:swim {seconds}s linear infinite}}@keyframes swim{{{swim}}}"
    )
    return svg(rows * PITCH - 3, f"{FIRST_LINE} {SECOND_LINE}".title(), css, "".join(out))


def title(t, word):
    """A pixel section title with a light running down the rest of the row."""
    pitch, lit = 4, pixels(word)
    out = [
        f'<rect x="{x * pitch}" y="{y * pitch}" width="3.2" height="3.2" rx=".6" fill="{t["levels"][4]}"/>'
        for x, y in lit[0]
    ]
    first = (lit[1] * pitch) // PITCH + 2
    for x in range(first, COLS):
        out.append(f'<rect class="run" x="{x * PITCH}" y="9" width="10" height="10" rx="2" style="--i:{x - first}"/>')
    css = (
        f".run{{fill:{t['levels'][0]};animation:run 6s linear infinite;animation-delay:calc(var(--i)*45ms)}}"
        f"@keyframes run{{0%,14%,100%{{fill:{t['levels'][0]}}}2%{{fill:{t['snake']}}}7%{{fill:{t['levels'][2]}}}}}"
    )
    return svg(28, word.title(), css, "".join(out))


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
        folder = root / "assets"
        drawings = {"header": header, "title-stats": lambda t: title(t, "STATS"), "title-snake": lambda t: title(t, "SNAKE")}
    elif what == "stats":
        login, token = os.environ.get("GITHUB_USER"), os.environ.get("GITHUB_TOKEN")
        if not (login and token):
            sys.exit("stats needs GITHUB_USER and GITHUB_TOKEN. GitHub Actions sets both for you.")
        data = fetch(login, token)
        folder, drawings = root / "dist", {"stats": lambda t: stats(t, data)}
    else:
        sys.exit(__doc__)
    folder.mkdir(exist_ok=True)
    for drawing, draw in drawings.items():
        for name, theme in THEMES.items():
            path = folder / f"{drawing}-{name}.svg"
            path.write_text(draw(theme), encoding="utf-8", newline="\n")
            print("wrote", path.relative_to(root))


if __name__ == "__main__":
    main()
