"""Redraw EthanShenx's five GitHub Profile Summary Cards using only Python's standard library."""
from calendar import month_abbr
from palettes import palette
from activity import activity, PROJECTS
from projects import project_row
from html import escape
from math import atan2, cos, sin, tau
from pathlib import Path
from urllib.request import urlopen
import re
import json
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
TITLES = json.loads((ROOT / "scripts/impact-titles.json").read_text())
FEED = "https://github-profile-summary-cards.vercel.app/api/cards/"
USER, NAME = "EthanShenx", "Yuchen Shen"


def fetch(card):
    if len(sys.argv) == 2:  # Optional directory of previously downloaded SVG cards
        data = (Path(sys.argv[1]) / (card + ".svg")).read_bytes()
    else:
        with urlopen(f"{FEED}{card}?username={USER}&theme=nord_bright&utcOffset=1", timeout=30) as response:
            data = response.read(250000)
    root = ET.fromstring(data)
    for el in root.iter():
        el.tag = el.tag.split("}")[-1]
    return root


def texts(root):
    return [t.text.strip() for t in root.iter("text") if t.text]


def numbers(string):
    return [float(n) for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?", string)]


def languages(card):
    root = fetch(card)
    names = texts(root)[1:]
    arcs = root.findall(".//g[@class='arc']/path")
    if not 1 <= len(names) == len(arcs) <= 5:
        raise ValueError("Language legend and arcs disagree")
    # Read the angular span of each outer arc, relative to the displayed top five.
    data = []
    for name, path in zip(names, arcs):
        x, y, rx, ry, rotation, large, sweep, u, v = numbers(path.get("d"))[:9]
        share = (atan2(v, u) - atan2(y, x)) % tau / tau
        data.append((name, share if len(names) > 1 else 1.0))
    if abs(sum(p for _, p in data) - 1) > .0001:
        raise ValueError("Incomplete distribution")
    return data


def axis(root):
    # Separate numeric y-axis ticks from the x-axis by the position of their labels.
    ticks = [g for g in root.findall(".//g[@class='tick']") if g.find("text").get("x")]
    values = [(numbers(t.get("transform"))[1], float(t.findtext("text").replace(",", ""))) for t in ticks]
    (y0, lo), (y1, hi) = max(values), min(values)
    if lo != 0 or hi <= 0:
        raise ValueError("Unexpected y-axis")
    return hi / (y0 - y1)


def read_data():
    profile = fetch("profile-details")
    _, contributions, repositories, joined, company = texts(profile)[:5]
    tenure = re.fullmatch(r"Joined GitHub (.+) ago", joined).group(1)
    paths = list(profile.iter("path"))
    curve = next(p.get("d") for p in paths if p.get("d").startswith("M0,110C"))
    scale = axis(profile)
    parts = curve.split("L")[0].split("C")
    points = [numbers(s)[-2:] for s in parts]
    points = [(x, round((110 - y) * scale)) for x, y in points]
    dates = [(numbers(g.get("transform"))[0] - .5, g.findtext("text"))
             for g in profile.findall(".//g[@class='tick']") if "/" in g.findtext("text")]
    hours = fetch("productive-time")
    per_unit = axis(hours)
    hourly = [round(float(r.get("height")) * per_unit) for r in hours.findall(".//rect[@class='bar']")]
    stats = fetch("stats")
    values = texts(stats)
    if len(hourly) != 24 or len(values) != 11 or len(points) < 2 or not dates:
        raise ValueError("Unexpected format from GitHub Profile Summary Cards")
    # Retain only geometry for the original GitHub mark and five metric icons.
    icons = [e.get("d") for e in stats.iter("path")][:6]
    if len(icons) != 6 or any(not re.fullmatch(r"[MmZzLlHhVvCcSsQqTtAaEe0-9 +.,-]+", d) for d in icons):
        raise ValueError("Unexpected icon geometry")
    return dict(**activity(USER), company=company, metrics=[contributions.split()[0], repositories.split()[0], tenure],
                points=points, dates=dates, stats=values[6:], icons=icons, hourly=hourly,
                repos=languages("repos-per-language"), commits=languages("most-commit-language"))


def ceiling(value):
    return next(v for n in range(8) for v in (4*10**n, 6*10**n, 8*10**n, 10*10**n, 12*10**n,
                                              16*10**n, 20*10**n, 24*10**n, 32*10**n) if v >= value)


def render(d, dark=False, mobile=False):
    width = 510 if mobile else 1040
    top = 840 if mobile else 466
    height = top + (1348 if mobile else 716)
    header, panels, languages_ink = palette(dark)
    ground, border, title_ink, caption, grid, trace = header
    bg, edge, ink, dim, rule, accent, bar = panels
    colors = dict(zip(["Python","TeX","R","Jupyter Notebook","Shell","Java","HTML"], languages_ink))
    for name, _ in d["repos"] + d["commits"]:
        if name not in colors:
            colors[name] = f"hsl({len(colors)*137 % 360},65%,{68 if dark else 52}%)"
    recent = sum(d["recent"])
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">{NAME} (@{USER}) · GitHub statistics</title>
<desc id="desc">Calendar through {d["asof"].isoformat()}. {d["year"]:,} contributions in the past year, {recent:,} in the last 30 days. {d["active"]} active days and a longest streak of {d["streak"]} days. Language shares among the top five, account statistics and commits per hour in UTC+1. Data from GitHub Profile Summary Cards.</desc>
<style>text {{font-family:"Helvetica Neue",Arial,"Liberation Sans",sans-serif;font-variant-numeric:tabular-nums}}
@media (prefers-reduced-motion: no-preference) {{
  .curve {{animation: draw 1.2s ease-out}}
  @keyframes draw {{from {{stroke-dasharray: 1 1; stroke-dashoffset: 1}} to {{stroke-dasharray: 1 1; stroke-dashoffset: 0}}}}
  .bars {{transform-origin: 0 241px; animation: rise .75s ease-out}}
  @keyframes rise {{from {{transform: scaleY(.1)}} to {{transform: scaleY(1)}}}}
}}
</style>''']
    add = out.append

    def text(x, y, value, size=19, color=ink, weight=400, anchor="start", limit=None):
        fit = ""
        if limit and len(value)*size*.55 > limit:
            fit = f' textLength="{limit}" lengthAdjust="spacingAndGlyphs"'
        add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}"{fit}>{escape(str(value))}</text>')

    def mono(x, y, label, color=dim, size=15, anchor="start"):
        add(f'<text style="font-family:Menlo,Consolas,monospace;letter-spacing:.35px" x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(label))}</text>')

    def heading(x, y, value, size, color):
        # The fixed titles are outlined in Impact so SVG viewers need no local fonts.
        add(f'<g aria-label="{escape(value)}" transform="translate({x} {y}) scale({size/100})" fill="{color}"><title>{escape(value)}</title><path d="{TITLES[value]}"/></g>')

    def rect(x, y, w, h, fill, r=0, stroke="none"):
        add(f'<rect x="{x}" y="{y:.2f}" width="{w}" height="{h:.2f}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')

    def line(x, y, end, color=rule):
        add(f'<path d="M{x} {y:.2f}H{end}" stroke="{color}"/>')

    def dot(x, y, r, color):
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}"/>')

    def icon(idx, x, y, size, color):
        add(f'<path d="{d["icons"][idx]}" transform="translate({x} {y}) scale({size/16})" fill="{color}" fill-rule="evenodd"/>')

    def card(x, y, title):
        add(f'<g transform="translate({x} {y})">')
        rect(1, 1, 508, 294, bg, 13, edge)
        heading(28, 49, title, 28, ink)

    # Profile and year chart share a header, with separate columns on desktop.
    rect(0, 0, width, top, ground, 15, border)
    icon(5, 31, 25, 25, title_ink)
    mono(67, 44, "@"+USER, trace, 19)
    add(f'<path d="M304 46c-14-14-6-21 0-21s14 7 0 21z" fill="none" stroke="{caption}" stroke-width="1.6"/>')
    dot(304, 33, 2.6, caption)
    text(320, 43, "Cambridge, UK", 18, caption)
    heading(30, 111, NAME, 56, title_ink)
    mono(32, 145, "COMPUTATIONAL GENOMICS", trace, 19)
    for i, affiliation in enumerate(d["company"].split(" | ", 1)):
        text(32, 181+26*i, affiliation, 18, caption, limit=445)
    line(32, 229, 473, grid)
    for x, val, label in zip([32, 201, 350], d["metrics"], ["Contributions", "Public repos", "On GitHub"]):
        text(x, 273, val, 32, title_ink, 700, limit=125)
        text(x, 302, label, 18, caption)
    add(f'<g transform="translate({32 if mobile else 522} {329 if mobile else 0})">')
    heading(0, 38 if mobile else 54, "Contributions", 30, title_ink)
    w = 429 if mobile else 468
    mono(w+8, 35 if mobile else 51, f'{d["year"]:,} IN THE LAST YEAR', trace, 16, "end")
    base, h = (194, 124) if mobile else (270, 171)
    for col in range(24):
        for row in range(8):
            dot(47+col*(w-47)/23, base-h*(row+.5)/8, .95, grid)
    ymax = ceiling(max(y for x, y in d["points"]))
    for i in range(5):
        yy = base-h*i/4
        line(47, yy, w, grid)
        text(34, yy+6, str(ymax*i//4), 16, caption, anchor="end")
    def xx(x):
        return 47+(w-47)*x/d["points"][-1][0]
    pts = [(xx(x), base-y*h/ymax) for x, y in d["points"]]
    # Cubic interpolation with horizontal tangents at local extrema.
    curve = f"M{pts[0][0]} {pts[0][1]:.2f}"
    for (x, y), (u, v) in zip(pts, pts[1:]):
        curve += f"C{(x+u)/2:.2f} {y:.2f} {(x+u)/2:.2f} {v:.2f} {u:.2f} {v:.2f}"
    add(f'<path d="{curve}V{base}H47Z" fill="{trace}" fill-opacity=".14"/><path class="curve" pathLength="1" d="{curve}" stroke="{trace}" stroke-width="3.2" fill="none"/>')
    for x, y in pts:
        dot(x, y, 4.7, ground)
        dot(x, y, 3.1, trace)
    dot(*pts[-1], 10, trace + "33")
    dot(*pts[-1], 5, trace)
    for x, label in d["dates"]:
        year, month = label.split("/")
        if label in (d["dates"][0][1], d["dates"][-1][1]):
            month_label = month_abbr[int(month)]+" ’"+year
        else:
            month_label = month_abbr[int(month)]
        text(xx(x), base+31, month_label, 16, caption, anchor="middle")
    add('</g>')

    # Use full-resolution daily counts for the recent trend, not rounded headline values.
    strip = 579 if mobile else 334
    rect(0, strip, width, top-strip, "#0C2185" if not dark else "#0C2071", 14)
    rect(0, strip, width, 18, "#0C2185" if not dark else "#0C2071")
    previous = d["previous"]
    change = f"{(recent/previous-1):+.0%}" if previous else "—"
    mono(32, strip+30, "LAST 30 DAYS", caption)
    text(32, strip+72, f"{recent:,}", 32, title_ink, 700)
    text(135, strip+70, change, 21, trace, 700)
    text(32, strip+103, "vs prior 30 days", 17, caption)
    for i, n in enumerate(d["recent"]):
        ht = max(3, 70*n/max(1, max(d["recent"])))
        color = trace if n and n == max(d["recent"]) else ("#88AEFF" if n else "#495FB9")
        rect(238+i*8, strip+99-ht, 5.6, ht, color, 1)
    if mobile:
        line(32, strip+126, 477, grid)
    else:
        add(f'<path d="M507 {strip+24}v84" stroke="{grid}"/>')
    mono(32 if mobile else 546, strip+(159 if mobile else 30), "PAST YEAR", caption)
    y = strip+(201 if mobile else 72)
    for x, value, label in zip([32,172,342] if mobile else [546,704,866],
                               [str(d["active"]), str(d["streak"])+" days", str(d["best"])],
                               ["Active days", "Longest streak", "Peak daily count"]):
        text(x, y, value, 29, title_ink, 700)
        text(x, y+30, label, 17, caption)
    positions = ([(0,top+20+i*316) for i in range(4)] if mobile else
                 [(0,top+20),(530,top+20),(0,top+336),(530,top+336)])
    for pos, key, title in zip(positions, ["repos","commits"], ["Languages by Repository","Languages by Commit"]):
        card(*pos, title)
        data = d[key]
        mono(480, 46, f"TOP {len(data)}", dim, 15, "end")
        for k in range(60):
            rad = k*tau/60
            r = 101 if k%5 == 0 else 97
            add(f'<path d="M{118+94*cos(rad):.1f} {173+94*sin(rad):.1f}L{118+r*cos(rad):.1f} {173+r*sin(rad):.1f}" stroke="{dim if k%5==0 else edge}" stroke-width="1.5"/>')
        start = -tau/4
        for i, (name, share) in enumerate(data):
            color = colors[name]
            gap = min(.021, share*tau*.15)
            a, b = start + gap, start + share*tau - gap
            start += share*tau
            x, y = 118 + 77*cos(a), 173 + 77*sin(a)
            u, v = 118 + 77*cos(b), 173 + 77*sin(b)
            add(f'<path d="M{x:.3f} {y:.3f} A77 77 0 {int(b-a>tau/2)} 1 {u:.3f} {v:.3f}" fill="none" stroke="{color}" stroke-width="25"/>')
            row = 99+i*39
            dot(241, row-6, 6, color)
            text(258, row, name, 18, ink, limit=156)
            text(482, row, f"{share:.1%}", 18, ink, 600, "end")
            if i+1 < len(data):
                line(236, row+14, 482)
        leader, share = data[0]
        text(118, 171, f"{share:.1%}", 27, ink, 700, "middle")
        text(118, 195, leader.replace("Jupyter Notebook", "Jupyter"), 16, dim, 500, "middle", limit=102)
        add('</g>')

    card(*positions[2], "GitHub Stats")
    for i, (label, value) in enumerate(zip(["Stars", "Commits", "Pull requests", "Issues", "Repositories contributed to"], d["stats"])):
        y = 96+42*i
        icon(i, 29, y-17, 20, accent)
        text(63, y, label, 19)
        text(480, y, value, 21, ink, 700, "end")
        if i < 4:
            line(29, y+15, 481)
    add('</g>')

    card(*positions[3], "Commits by Hour")
    mono(482, 46, "UTC+1", dim, 16, "end")
    hours = d["hourly"]
    peak = max(hours)
    ymax = ceiling(peak)
    for i in range(5):
        y = 241 - 38*i
        line(63, y, 482)
        text(49, y+5, str(ymax*i//4), 16, dim, 400, "end")
    add('<g class="bars">')
    for i, value in enumerate(hours):
        x = 67 + 17.3*i
        ht = 152*value/ymax
        if value:
            rect(round(x, 2), 241-ht, 12.5, ht, accent if value == peak else bar, 3)
    add('</g>')
    for i in (0, 6, 12, 18, 23):
        text(73+17.3*i, 270, f"{i:02}", 16, dim, anchor="middle")
    if peak:
        hour = hours.index(peak)
        if all(abs(hour - tick) >= 2 for tick in (0, 6, 12, 18, 23)):
            text(73+17.3*hour, 270, f"{hour:02}", 16, accent, 700, "middle")
    add('</g>')
    heading(3, height-20, "Selected Projects", 30, ink)
    if not mobile:
        mono(width-4, height-23, "LAST PUSH  /  UTC", dim, 15, "end")
    add('</svg>')
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    data = read_data()
    outputs = {}
    for dark in (False, True):
        for mobile in (False, True):
            filename = "dashboard" + ("-mobile" if mobile else "") + ("-dark" if dark else "") + ".svg"
            svg = render(data, dark, mobile)
            ET.fromstring(svg)
            outputs[filename] = svg
            for project in PROJECTS:
                row = project_row(project, data["projects"][project], TITLES[project], dark, mobile)
                ET.fromstring(row)
                outputs[filename.replace("dashboard", project)] = row
    for filename, svg in outputs.items():
        dest = ROOT / "assets" / filename
        if not dest.exists() or dest.read_bytes() != svg.encode("utf-8"):
            dest.write_text(svg, encoding="utf-8")
