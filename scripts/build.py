"""Builds the animated SVGs of this profile. Standard library only.

  python scripts/build.py                   rebuild assets/*.svg
  python scripts/build.py contrib OUT.svg   contribution matrix (needs GITHUB_TOKEN)
"""
import datetime as dt
import json
import math
import os
import pathlib
import random
import re
import sys
import urllib.request
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = (ROOT / "scripts/mono.css").read_text()
BG, PANEL, LINE, DIM, INK, MINT, ICE = (
    "#04100c", "#071a14", "#14503b", "#5f9c86", "#dcfaee", "#4dffb4", "#8fd3ff")
CW = 0.6  # glyph width / font size
BASE = FONT + f"""text{{font-family:G,ui-monospace,Consolas,monospace;font-weight:500;white-space:pre}}
.b{{font-weight:800}}
@keyframes tw{{0%,100%{{opacity:.95}}50%{{opacity:.25}}}}
@keyframes bl{{50%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.mv{{display:none}}}}"""


def svg(w, h, body, css="", label="", radius=18):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{escape(label)}"><title>{escape(label)}</title><style>{BASE}{css}</style>'
            f'<clipPath id="f"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>'
            f'<g clip-path="url(#f)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}</g></svg>')


def bits(rng, n):
    return "".join(rng.choice("01") for _ in range(n))


def rain(rng, w, h, step=26, size=15, opacity=lambda x: 0.3):
    out = []
    for i in range(int(w / step) + 1):
        x, n = i * step + 6, rng.randint(7, 15)
        spans = "".join(
            f'<tspan x="{x}" dy="{size + 3}" fill="{INK if k == n - 1 else MINT}" '
            f'opacity="{(k + 1) / n:.2f}">{c}</tspan>' for k, c in enumerate(bits(rng, n)))
        dur = rng.uniform(6, 13)
        out.append(f'<g opacity="{opacity(x):.2f}"><text class="r mv" font-size="{size}" '
                   f'style="animation-duration:{dur:.1f}s;animation-delay:-{rng.uniform(0, dur):.1f}s">{spans}</text></g>')
    css = (f'.r{{animation:fall linear infinite}}@keyframes fall{{from{{transform:translateY(-{15 * (size + 3) + 10}px)}}'
           f'to{{transform:translateY({h + 10}px)}}}}')
    return "".join(out), css


def bezier(p0, p1, p2, p3, n=14):
    for i in range(1, n + 1):
        t, u = i / n, 1 - i / n
        yield tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d
                    for a, b, c, d in zip(p0, p1, p2, p3))


def head_outline():
    """A head in profile, facing left, in a 100 x 120 box."""
    cur = (55, 4)
    pts = [cur]
    for c in [((35, 3), (20, 14), (18, 32)), ((17, 38), (18, 42), (16, 47)), ((14, 52), (9, 58), (7, 63)),
              ((6, 66), (9, 67), (13, 68)), ((13, 71), (10, 72), (10, 74)), ((10, 76), (14, 77), (14, 78)),
              ((11, 79), (11, 82), (14, 84)), ((16, 86), (13, 88), (14, 91)), ((15, 98), (23, 99), (31, 97)),
              ((37, 96), (41, 97), (42, 101)), ((43, 108), (40, 114), (36, 122))]:
        pts += bezier(cur, *c)
        cur = c[2]
    cur = (84, 122)
    pts.append(cur)
    for c in [((80, 108), (82, 98), (87, 86)), ((96, 72), (98, 58), (96, 44)), ((93, 18), (76, 5), (55, 4))]:
        pts += bezier(cur, *c)
        cur = c[2]
    return pts


def inside(x, y, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def pulse(path, dur, begin, color=ICE, r=3.4):
    return (f'<circle class="mv" r="{r}" fill="{color}"><animateMotion dur="{dur:.1f}s" begin="-{begin:.1f}s" '
            f'repeatCount="indefinite" path="{path}"/></circle>')


def typed(x, y, size, text, start, end, hold, cycle, uid, fill=INK, cls="", first=False):
    """Types text between start and end, keeps it until hold, inside a loop."""
    w = len(text) * size * CW + 4
    ks = [0, start, end, hold, min(hold + 0.15, cycle), cycle]
    key = ";".join(f"{k / cycle:.4f}" for k in ks)
    vals = f"0;0;{w:.0f};{w:.0f};0;0"
    return (f'<clipPath id="{uid}"><rect x="{x}" y="{y - size}" height="{size * 1.4:.0f}" width="{w if first else 0:.0f}">'
            f'<animate attributeName="width" dur="{cycle}s" repeatCount="indefinite" keyTimes="{key}" values="{vals}"/>'
            f'</rect></clipPath><text class="{cls}" clip-path="url(#{uid})" x="{x}" y="{y}" font-size="{size}" '
            f'fill="{fill}">{escape(text)}</text>')


def hero():
    rng = random.Random(11)
    w, h = 1000, 440
    body, css = rain(rng, w, h, opacity=lambda x: 0.16 if x < 560 else 0.3)
    css += "".join(f".t{i}{{animation:tw {2.2 + i * .7:.1f}s ease-in-out -{i * .9:.1f}s infinite}}" for i in range(5))
    sx, sy, ox, oy = 3.75, 3.55, 590, 18
    poly = [(ox + x * sx, oy + y * sy) for x, y in head_outline()]
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in poly) + "Z"
    body += f'<path d="{d}" fill="{BG}" fill-opacity=".9" stroke="{MINT}" stroke-opacity=".55" stroke-width="1.6"/>'
    bx, by, rx, ry = ox + 57 * sx, oy + 37 * sy, 31 * sx, 25 * sy

    rows = {}
    for r in range(int(h / 13) + 1):
        for c in range(44):
            x, y = 600 + c * 9.2, 22 + r * 13
            if not all(inside(x + a, y - 4 + b, poly) for a in (-1, 8) for b in (-5, 5)):
                continue
            if ((x - bx) / (rx + 10)) ** 2 + ((y - by) / (ry + 10)) ** 2 < 1:
                continue
            rows.setdefault((r, rng.randrange(5)), []).append((x, y))
    for (_, g), cells in rows.items():
        xs = " ".join(f"{x:.0f}" for x, _ in cells)
        body += (f'<text class="t{g}" x="{xs}" y="{cells[0][1]}" font-size="13" fill="{MINT}">'
                 f'{bits(rng, len(cells))}</text>')

    nodes = []
    while len(nodes) < 24:
        a, q = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        p = (bx + rx * q * math.cos(a), by + ry * q * math.sin(a))
        if all(math.dist(p, n) > 33 for n in nodes):
            nodes.append(p)
    edges = {tuple(sorted((i, j))) for i, p in enumerate(nodes)
             for j in sorted(range(len(nodes)), key=lambda k: math.dist(p, nodes[k]))[1:4]}
    for i, j in sorted(edges):
        (x1, y1), (x2, y2) = nodes[i], nodes[j]
        body += f'<path d="M{x1:.0f} {y1:.0f}L{x2:.0f} {y2:.0f}" stroke="{ICE}" stroke-opacity=".35" stroke-width="1.3"/>'
    for n, (i, j) in enumerate(sorted(edges)):
        if n % 2 == 0:
            (x1, y1), (x2, y2) = nodes[i], nodes[j]
            body += pulse(f"M{x1:.0f} {y1:.0f}L{x2:.0f} {y2:.0f}", rng.uniform(1.3, 2.6), rng.uniform(0, 3), r=2.6)
    for i, (x, y) in enumerate(nodes):
        body += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{6 if i % 4 == 0 else 4}" fill="{INK if i % 4 == 0 else ICE}" '
                 f'class="t{i % 5}"/>')

    # The name decodes itself from random bits, letter by letter.
    size, x0, y0, cyc = 84, 52, 206, 14
    for i, ch in enumerate("RIO ALFIAN"):
        if ch == " ":
            continue
        x, t = x0 + i * size * CW, 4 + i * 2.2
        css += (f"@keyframes l{i}{{0%,{t:.1f}%{{opacity:0}}{t + .1:.1f}%,97%{{opacity:1}}97.1%,100%{{opacity:0}}}}"
                f"@keyframes d{i}{{0%,{t:.1f}%{{opacity:1}}{t + .1:.1f}%,97%{{opacity:0}}97.1%,100%{{opacity:1}}}}")
        body += f'<text class="b" x="{x:.1f}" y="{y0}" font-size="{size}" fill="{INK}" style="animation:l{i} {cyc}s infinite">{ch}</text>'
        body += f'<g class="mv" style="animation:d{i} {cyc}s infinite" opacity="0">'
        for k in range(2):
            body += (f'<text class="b" x="{x:.1f}" y="{y0}" font-size="{size}" fill="{MINT}" '
                     f'style="animation:bl .{2 + i % 3}s steps(1) -{k * (2 + i % 3) / 20}s infinite">{(i + k) % 2}</text>')
        body += "</g>"

    lines = ["I build AI agents", "I ship web and mobile apps", "I turn data into decisions"]
    part = 4.5
    for i, t in enumerate(lines):
        s = i * part
        body += typed(x0 + 34, 262, 27, t, s + .2, s + 1.9, s + 4.1, part * 3, f"y{i}", MINT, first=i == 0)
    body += f'<text x="{x0}" y="262" font-size="27" fill="{DIM}">&gt;</text>'
    body += f'<text x="{x0}" y="112" font-size="20" fill="{DIM}">Informatics student, Bandung</text>'
    code = " ".join(f"{ord(c):08b}" for c in "RIO")
    body += f'<text class="t2" x="{x0}" y="330" font-size="20" fill="{MINT}">{code}</text>'
    body += f'<text x="{x0}" y="358" font-size="18" fill="{DIM}">that spells RIO in binary</text>'
    return svg(w, h, body, css, "Rio Alfian, informatics student in Bandung. I build AI agents, web and mobile apps.")


def terminal():
    w, h, cyc, size = 1000, 372, 18, 22
    body = (f'<rect width="{w}" height="46" fill="{PANEL}"/><path d="M0 46H{w}" stroke="{LINE}"/>'
            + "".join(f'<circle cx="{28 + i * 24}" cy="23" r="7" fill="{c}"/>' for i, c in enumerate((LINE, DIM, MINT)))
            + f'<text x="{w / 2}" y="30" text-anchor="middle" font-size="18" fill="{DIM}">rio@bandung</text>')
    t, y = .4, 88
    for i, (cmd, ans) in enumerate([
            ("whoami", "Rio Alfian, informatics at UIN Sunan Gunung Djati Bandung"),
            ("cat focus.txt", "AI agents, full-stack web, mobile apps, data analysis"),
            ("ls shipped/", "qaluna (on Google Play)  drivefive  si-waris"),
            ("mail rio", "rlfiann26@gmail.com")]):
        body += f'<text x="32" y="{y}" font-size="{size}" fill="{DIM}">$</text>'
        body += typed(58, y, size, cmd, t, t + .7, cyc - .5, cyc, f"c{i}", MINT, "b", True)
        body += typed(58, y + 31, size, ans, t + 1, t + 1.9, cyc - .5, cyc, f"a{i}", INK, "", True)
        t, y = t + 2.5, y + 74
    body += f'<rect x="{w - 48}" y="{h - 48}" width="13" height="24" fill="{MINT}" style="animation:bl 1s steps(1) infinite"/>'
    return svg(w, h, body, "", "Terminal: Rio Alfian studies informatics at UIN Sunan Gunung Djati Bandung and focuses on "
               "AI agents, full-stack web, mobile apps and data analysis.")


STACK = [
    ("Languages", ["Python", "TypeScript", "JavaScript", "Kotlin", "Java", "C / C++", "Dart"]),
    ("Frontend", ["React", "Next.js", "Tailwind", "Bootstrap", "Vite", "HTML / CSS", "Figma"]),
    ("Backend", ["Node.js", "Express", "FastAPI", "Flask", "Supabase"]),
    ("Mobile", ["Flutter", "Android Studio"]),
    ("AI and data", ["PyTorch", "TensorFlow", "scikit-learn", "OpenCV"]),
    ("Systems", ["Git", "GitHub", "Docker", "Linux", "Google Cloud", "Bash"]),
]


def stack():
    rng = random.Random(4)
    w, gap, size, top = 1000, 92, 19, 34
    h = top + gap * (len(STACK) - 1) + 42 + 34
    css = f"@keyframes fire{{0%,12%,100%{{stroke:{LINE};fill:{PANEL}}}4%{{stroke:{MINT};fill:#0f4a35}}}}"
    css += ".n{animation:fire 6s linear infinite}"
    layers = []
    for r, (_, names) in enumerate(STACK):
        widths = [len(n) * size * CW + 26 for n in names]
        space = min(34, (w - 196 - sum(widths)) / max(1, len(names) - 1))
        x = 172 + (w - 196 - sum(widths) - space * (len(names) - 1)) / 2
        row = []
        for n, pw in zip(names, widths):
            row.append((n, x, top + r * gap, pw))
            x += pw + space
        layers.append(row)
    wires = pulses = pills = ""
    for r, (a, b) in enumerate(zip(layers, layers[1:])):
        links = [(p, q) for p in a for q in b]
        for p, q in links:
            x1, y1, x2, y2 = p[1] + p[3] / 2, p[2] + 42, q[1] + q[3] / 2, q[2]
            wires += f'<path d="M{x1:.0f} {y1}C{x1:.0f} {y1 + 28} {x2:.0f} {y2 - 28} {x2:.0f} {y2}"/>'
        for p, q in rng.sample(links, min(5, len(links))):
            x1, y1, x2, y2 = p[1] + p[3] / 2, p[2] + 42, q[1] + q[3] / 2, q[2]
            pulses += pulse(f"M{x1:.0f} {y1}C{x1:.0f} {y1 + 28} {x2:.0f} {y2 - 28} {x2:.0f} {y2}",
                            rng.uniform(1.6, 3), rng.uniform(0, 3), rng.choice((ICE, MINT)), 3)
    for r, (title, _) in enumerate(STACK):
        pills += f'<text x="26" y="{top + r * gap + 28}" font-size="{size}" fill="{DIM}">{title}</text>'
        for n, x, y, pw in layers[r]:
            pills += (f'<rect class="n" x="{x:.0f}" y="{y}" width="{pw:.0f}" height="42" rx="21" fill="{PANEL}" stroke="{LINE}" '
                      f'stroke-width="1.5" style="animation-delay:{r * .8 + rng.uniform(0, .5) - 6:.1f}s"/>'
                      f'<text class="b" x="{x + pw / 2:.0f}" y="{y + 28}" text-anchor="middle" font-size="{size}" fill="{INK}">{escape(n)}</text>')
    body = f'<g fill="none" stroke="{LINE}" stroke-opacity=".55">{wires}</g>{pulses}{pills}'
    return svg(w, h, body, css, "Tech stack drawn as a neural network. " + " ".join(f"{t}: {', '.join(n)}." for t, n in STACK))


def last_wins(markup):
    """Drops an attribute that is overridden later in the same tag."""
    def tag(m):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', m[2]))
        return f"<{m[1]}" + "".join(f' {k}="{v}"' for k, v in attrs.items()) + m[3] + ">"
    return re.sub(r"<(\w+)((?:\s+[\w-]+=\"[^\"]*\")+)\s*(/?)>", tag, markup)


def art(kind):
    """A small moving picture for each project, in a 130 x 130 box."""
    s = f'fill="none" stroke="{MINT}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "book":
        return (f'<path {s} d="M65 48C50 36 30 34 14 38V100C30 96 50 98 65 110C80 98 100 96 116 100V38C100 34 80 36 65 48V110"/>'
                + "".join(f'<path {s} stroke-width="2.4" stroke="{ICE}" pathLength="1" stroke-dasharray="1" d="M{x} {y}h30">'
                          f'<animate attributeName="stroke-dashoffset" values="1;0;0;1" keyTimes="0;.2;.9;1" dur="5s" begin="{b}s" repeatCount="indefinite"/></path>'
                          for x, y, b in ((24, 54, 0), (24, 68, .4), (24, 82, .8), (77, 54, 1.2), (77, 68, 1.6), (77, 82, 2)))
                + f'<path fill="{INK}" class="t" d="M70 8a13 13 0 1 0 9 20a11 11 0 0 1-9-20z"/>')
    if kind == "car":
        return (f'<path {s} stroke="{LINE}" d="M0 104H130"/><path class="mv" {s} stroke="{ICE}" stroke-dasharray="16 14" d="M0 116H130">'
                f'<animate attributeName="stroke-dashoffset" values="0;30" dur=".6s" repeatCount="indefinite"/></path>'
                f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -2;0 0" dur=".5s" repeatCount="indefinite"/>'
                f'<path {s} fill="{PANEL}" d="M10 92V74L28 68L42 48H84L102 68L120 74V92Z"/><path {s} stroke="{ICE}" d="M40 68L49 56H62V68ZM72 56H81L92 68H72Z"/></g>'
                + "".join(f'<circle cx="{x}" cy="93" r="11" fill="{BG}" stroke="{MINT}" stroke-width="3"/><path {s} stroke-width="2" d="M{x} 86V100">'
                          f'<animateTransform attributeName="transform" type="rotate" values="0 {x} 93;360 {x} 93" dur=".9s" repeatCount="indefinite"/></path>' for x in (36, 96)))
    if kind == "tree":
        ends, out = ((20, 108), (50, 108), (80, 108), (110, 108)), ""
        for i, (x, y) in enumerate(ends):
            mx = 35 if i < 2 else 95
            p = f"M65 24C65 44 {mx} 40 {mx} 62C{mx} 84 {x} 80 {x} {y}"
            out += f'<path {s} stroke="{LINE}" d="{p}"/>' + pulse(p, 2.4, i * .6, ICE, 4)
        return out + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{PANEL}" stroke="{MINT}" stroke-width="3"/>'
                             for x, y, r in ((65, 22, 14), (35, 62, 10), (95, 62, 10)) + tuple((x, y, 9) for x, y in ends))
    if kind == "house":
        return (f'<path {s} d="M12 22H118V112H12ZM66 22V58M66 80V112M12 66H44M86 66H118"/>'
                + "".join(f'<circle class="mv" cx="30" cy="42" fill="none" stroke="{ICE}" stroke-width="2"><animate attributeName="r" values="4;46" dur="3s" begin="-{b}s" repeatCount="indefinite"/>'
                          f'<animate attributeName="opacity" values=".9;0" dur="3s" begin="-{b}s" repeatCount="indefinite"/></circle>' for b in (0, 1, 2))
                + f'<circle cx="30" cy="42" r="5" fill="{ICE}"/><circle cx="92" cy="92" r="6" fill="{INK}"><animateMotion dur="8s" repeatCount="indefinite" path="M0 0L-26 -22L-48 -2L-26 -22L0 -52L-26 -22Z"/></circle>')
    if kind == "plant":
        return (f'<path {s} stroke="{LINE}" d="M10 112H120"/><path {s} d="M65 112V50M65 84C44 84 34 72 32 56C52 56 64 66 65 84M65 70C84 70 96 58 98 42C78 42 66 52 65 70"/>'
                + "".join(f'<path class="mv" {s} stroke="{ICE}" d="M{x} 0v9"><animateTransform attributeName="transform" type="translate" values="0 4;0 96" dur="1.6s" begin="-{b}s" repeatCount="indefinite"/>'
                          f'<animate attributeName="opacity" values="0;1;1;0" dur="1.6s" begin="-{b}s" repeatCount="indefinite"/></path>' for x, b in ((20, 0), (48, .9), (84, .4), (110, 1.2))))
    return (f'<path {s} d="M14 36V14H36M94 14H116V36M116 94V116H94M36 116H14V94"/><path {s} stroke="{ICE}" d="M65 28C44 28 38 44 40 62C42 84 54 100 65 100C76 100 88 84 90 62C92 44 86 28 65 28ZM54 78C60 84 70 84 76 78"/>'
            f'<circle cx="54" cy="58" r="4" fill="{INK}"/><circle cx="76" cy="58" r="4" fill="{INK}"/>'
            f'<path class="mv" {s} d="M18 0H112"><animateTransform attributeName="transform" type="translate" values="0 22;0 108;0 22" dur="3.4s" repeatCount="indefinite"/></path>')


PROJECTS = [
    ("qaluna", "QALUNA", ["Offline-first app to manage", "Quran schools. Team project,", "live on Google Play."], "Flutter", "book"),
    ("drivefive", "DriveFive", ["Vehicle rental site with", "24-hour booking blocks.", "Team project."], "React, Express", "car"),
    ("siwaris", "Si-Waris", ["Splits an estate by Islamic", "inheritance rules, right in", "the browser."], "JavaScript", "tree"),
    ("denah-hidup", "Denah Hidup", ["Estimates which room a phone", "is in from Wi-Fi signal.", "Random Forest from scratch."], "JavaScript", "house"),
    ("pranala-tani", "Pranala Tani", ["Farm weather alerts with", "explainable risk scores and", "a human check."], "Python", "plant"),
    ("face-attendance", "Face Attendance", ["Takes attendance from a", "webcam by matching faces", "in real time."], "TypeScript", "face"),
]


def card(name, title, desc, lang, kind):
    w, h = 490, 226
    rng = random.Random(name)
    strip = bits(rng, 60)
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="17" fill="{PANEL}" stroke="{LINE}" stroke-width="2"/>'
            f'<text class="b" x="26" y="50" font-size="29" fill="{INK}">{title}</text>'
            + "".join(f'<text x="26" y="{86 + i * 26}" font-size="18" fill="{INK}" opacity=".82">{escape(t)}</text>' for i, t in enumerate(desc))
            + f'<text x="26" y="172" font-size="18" fill="{MINT}">{lang}</text><g transform="translate(340 28)">{last_wins(art(kind))}</g>'
            f'<g opacity=".45"><text class="s" x="0" y="211" font-size="16" fill="{MINT}">{strip * 2}</text></g>')
    css = (f".s{{animation:sl 26s linear infinite}}@keyframes sl{{to{{transform:translateX(-{60 * 16 * CW:.0f}px)}}}}"
           ".t{animation:tw 3s infinite}")
    return svg(w, h, body, css, f"{title}: {' '.join(desc)} {lang}.")


def fetch_days(login):
    q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": login}}).encode(),
                                 {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"})
    cal = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [[(d["date"], d["contributionCount"]) for d in wk["contributionDays"]] for wk in cal["weeks"]]


def contrib(total, weeks):
    """One bit per day: 1 if there was a contribution, 0 if not."""
    w, h, cell, left, top = 1000, 264, 17.6, 34, 52
    days = [d for wk in weeks for d in wk]
    best = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    active = sum(1 for _, n in days if n)
    peak = sorted(n for _, n in days if n)
    hi = peak[int(len(peak) * .8)] if peak else 1
    body, last = "", None
    for c, wk in enumerate(weeks):
        x = left + c * cell
        month = dt.date.fromisoformat(wk[0][0]).strftime("%b")
        if month != last and c < len(weeks) - 2 and (last is not None or dt.date.fromisoformat(wk[0][0]).day < 15):
            body += f'<text x="{x:.0f}" y="30" font-size="15" fill="{DIM}">{month}</text>'
        last = month
        g = ""
        for date, n in wk:
            y = top + (dt.date.fromisoformat(date).isoweekday() % 7) * 22 + 12
            fill, op = (MINT, .5 + .5 * min(1, n / hi)) if n else (DIM, .3)
            g += (f'<text x="{x:.0f}" y="{y}" font-size="18" fill="{INK if n >= hi and n else fill}" '
                  f'opacity="{op:.2f}"{" font-weight=" + chr(34) + "800" + chr(34) if n else ""}>{1 if n else 0}</text>')
        body += f'<g class="w" style="animation-delay:{c * .09 - 9:.2f}s">{g}</g>'
    beam = len(weeks) * cell
    body += (f'<rect class="mv" x="{left - 4}" y="{top - 8}" width="3" height="158" fill="{ICE}">'
             f'<animateTransform attributeName="transform" type="translate" values="0 0;{beam:.0f} 0" dur="9s" keyTimes="0;1" repeatCount="indefinite"/></rect>')
    body += (f'<text x="{left}" y="{h - 20}" font-size="19" fill="{INK}">{total} contributions in a year, '
             f'{active} active days, best streak {best} days</text>')
    css = (".w{animation:hit 9s linear infinite}@keyframes hit{0%{opacity:1;transform:translateY(-4px)}"
           "7%{opacity:1;transform:none}100%{opacity:.65}}")
    return svg(w, h, body, css, f"{total} contributions in the last year, {active} active days, best streak {best} days.")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "contrib":
        out = pathlib.Path(sys.argv[2])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(contrib(*fetch_days(os.environ.get("GITHUB_REPOSITORY_OWNER", "rlfian"))), encoding="utf-8")
        return
    files = {"hero": hero(), "terminal": terminal(), "stack": stack()}
    files |= {f"project-{p[0]}": card(*p) for p in PROJECTS}
    for name, text in files.items():
        (ROOT / "assets" / f"{name}.svg").write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}.svg {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
