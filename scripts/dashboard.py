"""Redraw EthanShenx's five GitHub Profile Summary Cards using only Python's standard library."""
from calendar import month_abbr
from palettes import palette
from activity import activity, PROJECTS
from projects import project_row
from summary import overview
from typography import CSS, NAME_SIZE, METRIC, HEADING, BODY, CAPTION, BOLD, label as svg_label
from math import atan2, cos, sin, tau
from pathlib import Path
from urllib.request import urlopen
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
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
    top = 718 if mobile else 390
    height = top + (1080 if mobile else 540)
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
<style>{CSS}
@media (prefers-reduced-motion: no-preference) {{
  .curve {{animation: draw 1.2s ease-out}}
  @keyframes draw {{from {{stroke-dasharray: 1 1; stroke-dashoffset: 1}} to {{stroke-dasharray: 1 1; stroke-dashoffset: 0}}}}
  .bars {{transform-origin: 0 200px; animation: rise .75s ease-out}}
  @keyframes rise {{from {{transform: scaleY(.1)}} to {{transform: scaleY(1)}}}}
}}
</style>''']
    add = out.append

    def text(x, y, value, size=BODY, color=ink, weight=400, anchor="start", limit=None):
        add(svg_label(x, y, value, size, color, weight, anchor, limit))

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
        rect(1, 1, 508, 252, bg, 13, edge)
        text(24, 38, title, HEADING, ink, BOLD)

    # Profile and year chart share a header, with separate columns on desktop.
    rect(0, 0, width, top, ground, 15, border)
    icon(5, 27, 19, 22, title_ink)
    text(58, 36, "@"+USER, BODY, title_ink)
    add(f'<path d="M336 38c-13-13-6-19 0-19s13 6 0 19z" fill="none" stroke="{caption}" stroke-width="1.6"/>')
    dot(336, 26.5, 2.4, caption)
    text(352, 35, "Cambridge, UK", CAPTION, caption)
    text(26, 88, NAME, NAME_SIZE, title_ink, BOLD)
    text(28, 116, "Computational genomics", BODY, trace, BOLD)
    for i, affiliation in enumerate(d["company"].split(" | ", 1)):
        text(28, 146+23*i, affiliation, BODY, caption, limit=452)
    line(28, 191, 480, grid)
    for x, val, caption_text in zip([28, 202, 357], d["metrics"], ["Contributions", "Public repos", "On GitHub"]):
        text(x, 229, val, METRIC, title_ink, BOLD, limit=125)
        text(x, 253, caption_text, CAPTION, caption)
    add(f'<g transform="translate({28 if mobile else 535} {268 if mobile else 0})">')
    text(0, 39, "Contributions", HEADING, title_ink, BOLD)
    w = 432 if mobile else 459
    text(w+12, 38, f'{d["year"]:,} in the last year', CAPTION, trace, BOLD, "end")
    base, h = (175, 111) if mobile else (226, 151)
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
        text(xx(x), base+27, month_label, CAPTION, caption, anchor="middle")
    add('</g>')

    # Use full-resolution daily counts for the recent trend, not rounded headline values.
    strip = 493 if mobile else 278
    strip_color = "#0C2071" if dark else "#0C2185"
    rect(0, strip, width, top-strip, strip_color, 14)
    rect(0, strip, width, 18, strip_color)
    previous = d["previous"]
    change = f"{(recent/previous-1):+.0%}" if previous else "—"
    text(28, strip+26, "Last 30 days", CAPTION, caption)
    text(28, strip+60, f"{recent:,}", METRIC, title_ink, BOLD)
    text(127, strip+59, change, BODY, trace, BOLD)
    text(28, strip+85, "vs. prior 30 days", CAPTION, caption)
    for i, n in enumerate(d["recent"]):
        ht = max(3, 62*n/max(1, max(d["recent"])))
        color = trace if n and n == max(d["recent"]) else ("#88AEFF" if n else "#495FB9")
        rect(240+i*8, strip+86-ht, 5.6, ht, color, 1)
    if mobile:
        line(28, strip+111, 482, grid)
    else:
        add(f'<path d="M507 {strip+20}v72" stroke="{grid}"/>')
    shift = 112 if mobile else 0
    text(28 if mobile else 535, strip+26+shift, "Past year", CAPTION, caption)
    for x, value, caption_text in zip([28,170,339] if mobile else [535,697,866],
                                      [str(d["active"]), str(d["streak"])+" days", str(d["best"])],
                                      ["Active days", "Longest streak", "Peak daily count"]):
        text(x, strip+60+shift, value, METRIC, title_ink, BOLD)
        text(x, strip+85+shift, caption_text, CAPTION, caption)
    positions = ([(0,top+16+i*270) for i in range(4)] if mobile else
                 [(0,top+16),(530,top+16),(0,top+286),(530,top+286)])
    for pos, key, title in zip(positions, ["repos","commits"], ["Languages by repository","Languages by commit"]):
        card(*pos, title)
        data = d[key]
        text(486, 37, f"Top {len(data)}", CAPTION, dim, 400, "end")
        for k in range(60):
            rad = k*tau/60
            r = 87 if k%5 == 0 else 83
            add(f'<path d="M{111+80*cos(rad):.1f} {147+80*sin(rad):.1f}L{111+r*cos(rad):.1f} {147+r*sin(rad):.1f}" stroke="{dim if k%5==0 else edge}" stroke-width="1.5"/>')
        start = -tau/4
        for i, (name, share) in enumerate(data):
            color = colors[name]
            gap = min(.021, share*tau*.15)
            a, b = start + gap, start + share*tau - gap
            start += share*tau
            x, y = 111 + 66*cos(a), 147 + 66*sin(a)
            u, v = 111 + 66*cos(b), 147 + 66*sin(b)
            add(f'<path d="M{x:.3f} {y:.3f} A66 66 0 {int(b-a>tau/2)} 1 {u:.3f} {v:.3f}" fill="none" stroke="{color}" stroke-width="20"/>')
            row = 80+i*36
            dot(228, row-6, 5, color)
            text(244, row, name, BODY, ink, limit=165)
            text(486, row, f"{share:.1%}", BODY, ink, BOLD, "end")
            if i+1 < len(data):
                line(223, row+12, 486)
        leader, share = data[0]
        text(111, 146, f"{share:.1%}", HEADING, ink, BOLD, "middle")
        text(111, 168, leader.replace("Jupyter Notebook", "Jupyter"), CAPTION, dim, 400, "middle", limit=92)
        add('</g>')

    card(*positions[2], "GitHub stats")
    for i, (label, value) in enumerate(zip(["Stars", "Commits", "Pull requests", "Issues", "Repositories contributed to"], d["stats"])):
        y = 80+36*i
        icon(i, 24, y-16, 19, accent)
        text(56, y, label)
        text(486, y, value, BODY, ink, BOLD, "end")
        if i < 4:
            line(24, y+12, 486)
    add('</g>')

    card(*positions[3], "Commits by hour")
    text(486, 37, "UTC+1", CAPTION, dim, 400, "end")
    hours = d["hourly"]
    peak = max(hours)
    ymax = ceiling(peak)
    for i in range(5):
        y = 200 - 33*i
        line(63, y, 482)
        text(49, y+5, str(ymax*i//4), 16, dim, 400, "end")
    add('<g class="bars">')
    for i, value in enumerate(hours):
        x = 67 + 17.3*i
        ht = 132*value/ymax
        if value:
            rect(round(x, 2), 200-ht, 12.5, ht, accent if value == peak else bar, 3)
    add('</g>')
    for i in (0, 6, 12, 18, 23):
        text(73+17.3*i, 230, f"{i:02}", 16, dim, anchor="middle")
    if peak:
        hour = hours.index(peak)
        if all(abs(hour - tick) >= 2 for tick in (0, 6, 12, 18, 23)):
            text(73+17.3*hour, 230, f"{hour:02}", 16, accent, 700, "middle")
    add('</g>')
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
            hero = overview(data, NAME, USER, dark, mobile)
            ET.fromstring(hero)
            outputs[filename.replace("dashboard", "dashboard-summary")] = hero
            for project in PROJECTS:
                row = project_row(project, data["projects"][project], dark, mobile)
                ET.fromstring(row)
                outputs[filename.replace("dashboard", project)] = row
    for filename, svg in outputs.items():
        dest = ROOT / "assets" / filename
        if not dest.exists() or dest.read_bytes() != svg.encode("utf-8"):
            dest.write_text(svg, encoding="utf-8")
