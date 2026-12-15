"""Draws the profile dashboard into assets/*.svg.

    GITHUB_TOKEN=... python3 build.py     live numbers from the GitHub API (what the workflow runs)
    python3 build.py --sample             made-up numbers, for previewing offline

Standard library only. Everything is drawn as pixels, so no fonts need to load inside the images.
"""
import json
import math
import os
import random
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from art import GLYPHS, PAL, GOAT, GOAT_ASLEEP, QUARK, BLOCK, HAND, GHOST

LOGIN = "AstroAli5"
OUT = Path(__file__).resolve().parent / "assets"
W = 840
BG, CARD, LINE = "#0b1026", "#0f1533", "#26316b"
INK, MUTED, DIM = "#eef1ff", "#9aa4d6", "#5a6499"
RED, YEL, CYAN, MINT = "#ff4d5e", "#ffd166", "#7df9ff", "#7dffb2"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
STILL = "@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"

PROJECTS = [  # file, repo, title, icon, lines of description, footer tags
    ("card-quark", "top-quark-tagging-ai-challenge", "TOP-QUARK TAGGING", QUARK,
     ["Finds top quarks in particle jets with a CNN", "and a graph network, then checks which one",
      "holds up when the detector gets noisy."], "MATLAB  ·  0.974 AUC"),
    ("card-place2mc", "place2mc", "PLACE2MC", BLOCK,
     ["Turns any real place on Earth into a Minecraft", "world for Java or Bedrock, with a walk-through",
      "that runs in your browser."], "Python  ·  OpenStreetMap"),
    ("card-cloak", "invisibility-cloak", "INVISIBILITY CLOAK", GHOST,
     ["Hold up a cloth and it turns see-through on", "your webcam, live. A Windows app with the",
      "computer vision in under 500 lines."], "Go  ·  WebView2  ·  Windows"),
    ("card-hand", "hands-detect-figer-motion", "HAND FIGURE", HAND,
     ["A glowing wire shape floats above your hand", "and morphs as you raise fingers. My fork adds",
      "an offline build and faster rendering."], "JavaScript  ·  MediaPipe  ·  fork"),
]
IMPACT = [  # big number, colour, caption
    ("0.974", YEL, ["ROC AUC tagging top", "quarks on 404,000", "test jets"]),
    ("1.2M", CYAN, ["jets trained on in", "one 35-minute run", "on a plain CPU"]),
    ("8/8", MINT, ["tests where the", "place2mc walk-through", "moves like the game"]),
    ("~50%", RED, ["faster rendering in", "my Hand Figure fork"]),
]
TIMELINE = [  # date, title, detail, colour
    ("JUL 2026", "Top-Quark Tagging", "first jets in MATLAB", YEL),
    ("SEP 28", "1.2M jets", "full training set, one CPU", YEL),
    ("NOV 17", "place2mc 0.5", "my school, in Minecraft", MINT),
    ("DEC 06", "place2mc 2.0", "rooms, stairs, lights", MINT),
    ("DEC 12", "Invisibility Cloak", "three versions in one night", RED),
    ("DEC 13", "Hand Figure fork", "about 50% faster glow", CYAN),
    ("NEXT", "?", "", INK),
]
LINKS = [  # file, label, url
    ("btn-walk", "WALK AROUND PLACE2MC",
     "https://raw.githack.com/AstroAli5/place2mc/main/examples/ala/Walk%20around%20ALA.html"),
    ("btn-hand", "TRY HAND FIGURE", "https://astroali5.github.io/hands-detect-figer-motion/"),
    ("btn-cloak", "GET THE CLOAK", "https://github.com/AstroAli5/invisibility-cloak/releases/latest"),
]


# ---------- drawing helpers ----------

def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def svg(h, body, style="", label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'shape-rendering="crispEdges" role="img" aria-label="{esc(label)}">'
            f'<style>{style} {STILL}</style>{body}</svg>\n')


def runs(rows, x, y, s, colour_of):
    """One path per colour, built from horizontal runs of equal pixels."""
    paths = {}
    for ry, row in enumerate(rows):
        rx = 0
        while rx < len(row):
            ch = row[rx]
            j = rx + 1
            while j < len(row) and row[j] == ch:
                j += 1
            if ch != ".":
                w = (j - rx) * s
                paths.setdefault(colour_of(ch), []).append(f"M{n(x + rx * s)} {n(y + ry * s)}h{n(w)}v{n(s)}h{n(-w)}z")
            rx = j
    return "".join(f'<path fill="{c}" d="{"".join(p)}"/>' for c, p in paths.items())


def sprite(rows, x, y, s):
    return runs(rows, x, y, s, lambda ch: "#" + PAL[ch])


def ptext(s, x, y, size, fill, anchor="start"):
    """Pixel text: 8x8 Press Start 2P glyphs, `size` screen pixels per font pixel; y is the top."""
    s = s.upper()
    width = len(s) * 8 * size
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    rows = []
    for ry in range(8):
        rows.append("".join(
            "#" if int(GLYPHS.get(ch, GLYPHS["?"])[ry * 2:ry * 2 + 2], 16) >> (7 - rx) & 1 else "."
            for ch in s for rx in range(8)))
    return runs(rows, x, y, size, lambda ch: fill)


def mono(s, x, y, size, fill, anchor="start", weight=400):
    return (f'<text x="{n(x)}" y="{n(y)}" font-family="{MONO}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" shape-rendering="auto">{esc(s)}</text>')


def box(x, y, w, h, fill=CARD, stroke=LINE, s=3):
    """A rectangle with stepped, pixel-rounded corners."""
    d = (f"M{x + 2 * s} {y}H{x + w - 2 * s}V{y + s}H{x + w - s}V{y + 2 * s}H{x + w}V{y + h - 2 * s}"
         f"H{x + w - s}V{y + h - s}H{x + w - 2 * s}V{y + h}H{x + 2 * s}V{y + h - s}H{x + s}V{y + h - 2 * s}"
         f"H{x}V{y + 2 * s}H{x + s}V{y + s}H{x + 2 * s}Z")
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'


def stars(rng, count, w, h, s=3):
    """A deterministic starfield; some stars twinkle on three staggered clocks."""
    out = []
    for i in range(count):
        x, y = rng.randrange(0, w // s) * s, rng.randrange(0, h // s) * s
        big = rng.random() < .18
        col = rng.choice((INK, INK, "#c9d4ff", YEL if big else CYAN))
        cls = f' class="t{i % 3}"' if i % 2 else ""
        if big:
            out.append(f'<path{cls} fill="{col}" d="M{x} {y - s}h{s}v{3 * s}h{-s}zM{x - s} {y}h{3 * s}v{s}h{-3 * s}z"/>')
        else:
            out.append(f'<rect{cls} x="{x}" y="{y}" width="{s}" height="{s}" fill="{col}" opacity="{rng.choice((.35, .6, .9))}"/>')
    return "".join(out)


TWINKLE = ("@keyframes tw { 0%, 100% { opacity: 1 } 50% { opacity: .15 } } "
           ".t0 { animation: tw 3.1s infinite } .t1 { animation: tw 4.3s 1s infinite } "
           ".t2 { animation: tw 5.7s 2s infinite }")
BOB = "@keyframes bob { 0%, 100% { transform: translateY(0) } 50% { transform: translateY(-7px) } } .bob { animation: bob 4s ease-in-out infinite }"
FLAME = ("@keyframes f1 { 0%, 49% { opacity: 1 } 50%, 100% { opacity: 0 } } "
         "@keyframes f2 { 0%, 49% { opacity: 0 } 50%, 100% { opacity: 1 } } "
         ".fa { animation: f1 .24s steps(1) infinite } .fb { animation: f2 .24s steps(1) infinite }")


def flames(x, y, s):
    """Two jetpack flame frames under the goat's boots, swapped four times a second."""
    colour = lambda c: "#" + PAL[c]
    fa = runs(["yy...yy", "AA...AA", ".A....A"], x, y, s, colour)
    fb = runs(["yy...yy", "yA...yA", "A....A."], x, y, s, colour)
    return f'<g class="fa">{fa}</g><g class="fb">{fb}</g>'


def planet(cx, cy, r, s):
    """A banded planet with a tilted ring, as pixels of size s; r is the radius in those pixels."""
    span = int(r * 2.3)
    rows = []
    for j in range(-span, span + 1):
        row = ""
        for i in range(-span, span + 1):
            u, v = i + .5, j + .5
            tilt = v + u * .28
            ring = abs(math.hypot(u / 2.1, tilt / .55) - r) < .9
            ball = math.hypot(u, v) <= r
            if ring and (tilt > 0 or not ball):      # the ring passes in front of the lower half only
                row += "5"
            elif ball:
                row += "3" if u * .55 + v * .8 > r * .55 else "12"[int((tilt + r) / (r / 3.2)) % 2]
            else:
                row += "."
        rows.append(row)
    cols = {"1": "#7b4fc4", "2": "#9a6be0", "3": "#4b2d86", "5": YEL}
    return runs(rows, cx - span * s, cy - span * s, s, lambda c: cols[c])


# ---------- the pictures ----------

def header():
    rng = random.Random(5)
    h = 270
    body = [f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#070a1c"/>'
            f'<stop offset="1" stop-color="#141a48"/></linearGradient></defs>',
            f'<rect width="{W}" height="{h}" fill="url(#sky)"/>', stars(rng, 90, W, h),
            planet(760, 238, 14, 4),
            '<g class="shoot"><path fill="#ffffff" d="M0 0h3v3h-3z"/><path fill="#ffffff" opacity=".55" d="M-6 -3h3v3h-3z"/>'
            '<path fill="#ffffff" opacity=".25" d="M-12 -6h3v3h-3z"/></g>',
            ptext("ALI MOHAMED", 44, 66, 5, INK),
            ptext("@ASTROALI5", 46, 124, 2, RED),
            mono("Particle physics with neural nets, real places", 44, 178, 16, MUTED),
            mono("in Minecraft, and a cloak that makes you disappear.", 44, 202, 16, MUTED),
            f'<g class="bob">{sprite(GOAT, 560, 34, 6)}{flames(560 + 8 * 6, 34 + 32 * 6, 6)}</g>']
    style = (TWINKLE + " " + BOB + " " + FLAME +
             " @keyframes shoot { 0% { transform: translate(120px, 20px); opacity: 0 } 3% { opacity: 1 }"
             " 12% { transform: translate(420px, 120px); opacity: 0 } 100% { transform: translate(420px, 120px); opacity: 0 } }"
             " .shoot { animation: shoot 9s 2s linear infinite; opacity: 0 }")
    return svg(h, "".join(body), style, "Ali Mohamed, AstroAli5: particle physics with neural nets, real places in "
               "Minecraft, and a cloak that makes you disappear. A pixel goat astronaut floats in space, horns through his helmet.")


def streaks(days):
    """(current, longest) runs of days with at least one contribution. Today not done yet doesn't break it."""
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c:
            current += 1
        elif i:          # a zero today is fine, a zero before today ends the streak
            break
    return current, longest


def dashboard(data):
    days = data["days"]
    cur, best = streaks(days)
    h = 268
    body = [box(1, 1, W - 2, h - 2)]
    # streak block
    body.append(ptext("STREAK", 28, 28, 1.5, MUTED))
    num = str(cur)
    body.append(ptext(num, 28, 52, 7, YEL))
    body.append(ptext("DAY" if cur == 1 else "DAYS", 28 + len(num) * 56 + 8, 84, 2, INK))
    body.append(mono(f"longest: {best} day{'s' if best != 1 else ''}", 28, 132, 13, MUTED))
    mood = (["Goat's awake.", "Keep it going."] if cur else ["Goat fell asleep.", "One commit wakes him up."])
    body.append(mono(mood[0], 28, 154, 13, INK))
    body.append(mono(mood[1], 28, 172, 13, INK))
    # the sky: one star per day, brighter on busier days; last 30 weeks, columns are weeks
    weeks = 30
    sx, sy, cell = 252, 46, 14
    body.append(ptext("EVERY STAR IS A DAY I SHIPPED CODE", sx, 26, 1.25, MUTED))
    pad = (6 - date.fromisoformat(days[-1][0]).isoweekday() % 7)   # blank cells after today, Sunday first
    tail = days[-(weeks * 7 - pad):]
    sky = []
    for k, (d, c) in enumerate(tail):
        col, row = divmod(k, 7)
        x, y = sx + col * cell + cell // 2, sy + row * cell + cell // 2
        if c == 0:
            sky.append(f'<rect x="{x - 1}" y="{y - 1}" width="2" height="2" fill="#26316b"/>')
        elif c < 3:
            sky.append(f'<rect x="{x - 2}" y="{y - 2}" width="4" height="4" fill="#6b7fe0"/>')
        elif c < 6:
            sky.append(f'<rect x="{x - 3}" y="{y - 3}" width="6" height="6" fill="#aebcff"/>')
        else:
            cls = f' class="t{k % 3}"'
            sky.append(f'<path{cls} fill="{YEL if c >= 10 else "#dfe5ff"}" d="M{x - 2} {y - 6}h4v12h-4zM{x - 6} {y - 2}h12v4h-12z"/>')
    last = len(tail) - 1
    tx, ty = sx + (last // 7) * cell, sy + (last % 7) * cell
    sky.append(f'<rect x="{tx}" y="{ty}" width="{cell}" height="{cell}" fill="none" stroke="{RED}" stroke-width="2"/>')
    body.append("".join(sky))
    # goat at the right edge, asleep when the streak is zero
    body.append(f'<g class="bob">{sprite(GOAT if cur else GOAT_ASLEEP, 700, 20, 4)}'
                f'{flames(700 + 8 * 4, 20 + 32 * 4, 4) if cur else ""}</g>')
    if not cur:
        body.append(f'<g class="zz">{ptext("Z", 786, 26, 1.5, MUTED)}{ptext("Z", 800, 12, 1, MUTED)}</g>')
    # bottom row: totals and languages
    body.append(f'<path d="M24 200H816" stroke="{LINE}" stroke-width="2"/>')
    for v, lab, x in ((data["total"], "contributions", 28), (data["repos"], "public repos", 160),
                      (data["stars"], "stars", 268)):
        body.append(ptext(str(v), x, 214, 2.5, INK))
        body.append(mono(lab, x, 254, 12, MUTED))
    langs = data["langs"]
    total = sum(s for _, _, s in langs) or 1
    bx, bw, x = 380, 436, 380
    for name, colour, size in langs:
        w = max(4, round(bw * size / total))
        body.append(f'<rect x="{x}" y="214" width="{max(2, w - 3)}" height="12" fill="{colour}"/>')
        x += w
    lx = bx
    for name, colour, size in langs[:4]:
        label = f"{name} {round(100 * size / total)}%"
        body.append(f'<rect x="{lx}" y="244" width="10" height="10" fill="{colour}"/>')
        body.append(mono(label, lx + 16, 254, 12, MUTED))
        lx += 16 + len(label) * 7.4 + 18
    style = TWINKLE + " " + BOB + " " + FLAME + (" @keyframes zz { 0%, 100% { transform: translateY(0); opacity: 1 }"
                                                  " 50% { transform: translateY(-4px); opacity: .4 } } .zz { animation: zz 2.4s infinite }")
    label = (f"Live stats for {LOGIN}: {cur}-day streak, longest {best} days, {data['total']} contributions in the "
             f"last 12 months, {data['repos']} public repos, {data['stars']} stars. Languages: "
             + ", ".join(f"{n_} {round(100 * s / total)}%" for n_, _, s in langs[:4]) + ".")
    return svg(h, "".join(body), style, label)


def impact():
    h = 178
    body = [ptext("BY THE NUMBERS", 4, 4, 1.5, MUTED)]
    tw = (W - 3 * 16) // 4
    for i, (big, colour, lines) in enumerate(IMPACT):
        x = i * (tw + 16) + 1
        body.append(box(x, 26, tw - 2, h - 28))
        body.append(ptext(big, x + 18, 48, 4, colour))
        for j, line in enumerate(lines):
            body.append(mono(line, x + 18, 112 + j * 18, 13, MUTED))
    return svg(h, "".join(body), "", "By the numbers: " + "; ".join(f"{b} {' '.join(l)}" for b, _, l in IMPACT))


def card(title, icon, lines, tags, stars_):
    w, h = 412, 186
    s = 2 if len(icon) == 32 else 4
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'shape-rendering="crispEdges" role="img" aria-label="{esc(title.title())}: {esc(" ".join(lines))}">',
            box(1, 1, w - 2, h - 2), box(18, 18, 72, 72, "#0a0f28", LINE), sprite(icon, 22, 22, s),
            ptext(title, 106, 26, 1.75 if len(title) > 14 else 2, INK),
            mono(f"★ {stars_}", w - 22, 70, 13, YEL, "end"), mono(tags, 106, 70, 13, CYAN)]
    for j, line in enumerate(lines):
        body.append(mono(line, 20, 122 + j * 20, 13.5, MUTED))
    body.append("</svg>\n")
    return "".join(body)


def quote():
    h = 128
    body = [box(1, 1, W - 2, h - 2),
            ptext('"', 26, 28, 6, RED),
            mono("If it's on a map, I can build it.", 96, 56, 19, INK),
            mono("If it's on camera, I can make it disappear.", 96, 86, 19, INK),
            ptext("- ALI", W - 26, 100, 1.5, MUTED, "end")]
    return svg(h, "".join(body), "", "\"If it's on a map, I can build it. If it's on camera, I can make it disappear.\" Ali")


def timeline():
    h = 262
    body = [ptext("FLIGHT LOG", 4, 4, 1.5, MUTED)]
    y0 = 134
    xs = [70 + i * (W - 140) / (len(TIMELINE) - 1) for i in range(len(TIMELINE))]
    body.append(f'<path d="M{xs[0]} {y0}H{xs[-1]}" stroke="{LINE}" stroke-width="3" stroke-dasharray="6 6"/>')
    for i, ((when, title, detail, colour), x) in enumerate(zip(TIMELINE, xs)):
        up = i % 2 == 0
        if title == "?":
            body.append(f'<g class="blink">{ptext("?", x, y0 - 12, 3, INK, "middle")}</g>')
        else:
            body.append(f'<rect x="{n(x - 9)}" y="{y0 - 9}" width="18" height="18" fill="{colour}"/>'
                        f'<rect x="{n(x - 5)}" y="{y0 - 5}" width="6" height="6" fill="#ffffff" opacity=".6"/>')
        stem = (y0 - 38, y0 - 14) if up else (y0 + 14, y0 + 40)
        if title != "?":
            body.append(f'<path d="M{n(x)} {stem[0]}V{stem[1]}" stroke="{colour}" stroke-width="2" stroke-dasharray="2 4"/>')
        ty = 30 if up else y0 + 58
        body.append(ptext(when, x, ty, 1.5, colour, "middle"))
        if title != "?":
            body.append(mono(title, x, ty + 36, 13.5, INK, "middle", 700))
            body.append(mono(detail, x, ty + 56, 12, MUTED, "middle"))
        else:
            body.append(mono("ask me", x, ty + 36, 13, MUTED, "middle"))
    style = "@keyframes blink { 0%, 60% { opacity: 1 } 61%, 100% { opacity: 0 } } .blink { animation: blink 1.1s steps(1) infinite }"
    return svg(h, "".join(body), style, "Flight log: " + "; ".join(f"{a}, {b} ({c})" for a, b, c, _ in TIMELINE[:-1]) + ". Next: ?")


def button(label):
    w, h = 272, 52
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'shape-rendering="crispEdges" role="img" aria-label="{esc(label.title())}">'
            + box(1, 1, w - 2, h - 2, CARD, RED) + ptext(">", 18, 18, 2, RED)
            + ptext(label, 46, 21, 1.25 if len(label) > 16 else 1.5, INK) + "</svg>\n")


# ---------- data ----------

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount nodes { name isFork stargazerCount
    languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } } }"""


def live(token):
    req = urllib.request.Request("https://api.github.com/graphql",
                                 json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
                                 {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if "errors" in res:
        sys.exit(f"GitHub API error: {res['errors']}")
    u = res["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        if r["isFork"]:
            continue
        for e in r["languages"]["edges"]:
            name, colour = e["node"]["name"], e["node"]["color"] or "#8b8b8b"
            langs[name] = (colour, langs.get(name, (0, 0))[1] + e["size"])
    return dict(days=[(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]],
                total=cal["totalContributions"], repos=u["repositories"]["totalCount"],
                stars=sum(r["stargazerCount"] for r in repos),
                repo_stars={r["name"]: r["stargazerCount"] for r in repos},
                langs=sorted(((k, c, s) for k, (c, s) in langs.items()), key=lambda t: -t[2])[:6])


def sample():
    rng = random.Random(1)
    today = date(2026, 12, 15)
    days = [((today - timedelta(i)).isoformat(), rng.choice((0, 0, 0, 1, 2, 4, 7, 12)) if i > 3 else 2)
            for i in range(364, -1, -1)]
    return dict(days=days, total=sum(c for _, c in days), repos=4, stars=5,
                repo_stars={"top-quark-tagging-ai-challenge": 2, "place2mc": 1, "invisibility-cloak": 1,
                            "hands-detect-figer-motion": 1},
                langs=[("Python", "#3572A5", 50), ("MATLAB", "#e16737", 25), ("HTML", "#e34c26", 12),
                       ("Go", "#00ADD8", 9), ("Shell", "#89e051", 4)])


if __name__ == "__main__":
    token = os.environ.get("GITHUB_TOKEN")
    if "--sample" in sys.argv:
        data = sample()
    elif token:
        data = live(token)
    else:
        sys.exit("Set GITHUB_TOKEN, or run with --sample to preview with made-up numbers.")
    OUT.mkdir(exist_ok=True)
    files = {"header": header(), "dashboard": dashboard(data), "impact": impact(), "quote": quote(),
             "timeline": timeline()}
    for f, repo, title, icon, lines, tags in PROJECTS:
        files[f] = card(title, icon, lines, tags, data["repo_stars"].get(repo, 0))
    for f, label, _ in LINKS:
        files[f] = button(label)
    for name, text in files.items():
        (OUT / f"{name}.svg").write_text(text)
    print(f"wrote {len(files)} images to {OUT}")
