"""Clickable project rows. The miniatures are illustrations, not research results."""
from math import cos, sin, tau
from random import Random
from activity import PROJECTS
from palettes import palette


def thumbnail(name):
    out = ['<rect width="130" height="76" rx="8" fill="#1232BE"/>']
    rng = Random(81)
    if name == "DensiCell":
        for layer in range(10, 0, -1):
            pts = []
            for i in range(100):
                t = tau*i/100
                r = 1+.23*cos(2*t+.8)+.13*cos(3*t-1)+.09*sin(5*t+layer*.06)
                x = 64 + layer*4.5*cos(t)*r
                y = 38 + layer*3.55*sin(t)*r
                pts.append(f"{x:.1f},{y:.1f}")
            color = "#F7FF70" if layer <= 3 else "#92B6FF"
            out.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="1.1"/>')
        for i in range(40):
            out.append(f'<circle cx="{rng.uniform(8,122):.1f}" cy="{rng.uniform(6,70):.1f}" r="1.15" fill="white"/>')
    elif name == "scDECODE":
        for x,y,c in [(30,23,"#93CAFF"),(53,48,"#80A1FF"),(88,26,"#F5FF60"),(104,52,"#FFFFFF")]:
            for i in range(77):
                u,v = rng.gauss(0,1),rng.gauss(0,1)
                cx,cy = x+10*u,y+6*v-3*u
                if 5 < cx < 125 and 5 < cy < 71:
                    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rng.uniform(.7,2.1):.1f}" fill="{c}"/>')
    elif name == "BenchPlot":
        for i,width in enumerate([39,35,28,23,14]):
            y = 14+i*12
            out.append(f'<rect x="{50-width}" y="{y-3}" width="{width}" height="6" rx="1" fill="#F7FF70"/>')
            for j in range(5):
                color = "#96C5FF" if j%2 else "#FFFFFF"
                out.append(f'<circle cx="{65+13*j}" cy="{y}" r="{rng.uniform(1.2,5.2):.1f}" fill="{color}"/>')
    return "".join(out)


def project_row(name, pushed, title_path, dark, mobile):
    bg, edge, ink, dim, _, accent, _ = palette(dark)[1]
    width, height = (510,139) if mobile else (1040,104)
    x = 133 if mobile else 172
    scale = .78 if mobile else 1
    arrow = width-37
    date = pushed.strftime("%d %b %Y")
    first, second = PROJECTS[name]
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
<title>{name} · {first} {second} Last push {date} UTC</title>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="13" stroke="{edge}" fill="{bg}"/>
<g transform="translate({15 if mobile else 17} {39 if mobile else 14}) scale({scale})">{thumbnail(name)}</g>
<path d="{title_path}" fill="{ink}" transform="translate({x} {36 if mobile else 45}) scale(.27)"/>
<path d="M-8 8L8 -8M-6 -8H8V6" transform="translate({arrow} {30 if mobile else 52})" stroke="{accent}" stroke-width="2.5" fill="none"/>
<g font-family="Helvetica Neue,Arial,sans-serif" fill="{ink}" font-size="18">''']
    if mobile:
        out.append(f'<text x="{x}" y="65">{first}</text><text x="{x}" y="88">{second}</text>')
    else:
        out.append(f'<text x="{x}" y="75">{first} {second}</text>')
    x2, y2 = (x,118) if mobile else (820,58)
    label = ("Last push " if mobile else "")+date
    out.append(f'<text x="{x2}" y="{y2}" font-family="Menlo,monospace" font-size="16" fill="{dim}">{label}</text></g></svg>')
    return "\n".join(out)
