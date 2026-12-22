"""Compact profile. The expanded charts remain available on the full stats page."""
from html import escape
from datetime import timedelta
from palettes import palette
from typography import CSS, NAME_SIZE, HEADING, BODY, CAPTION, BOLD, label


def canvas(w, h, title, description):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
            f'<title>{escape(title)}</title><desc>{escape(description)}</desc><style>{CSS}</style>']


def skyline(values, dark):
    """Each column is a week. Paint from back to front, with the peak in yellow."""
    peak = max(1, max(values))
    parts = []
    for i, count in enumerate(values):
        week, weekday = divmod(i, 7)
        x = 64 + 8.25 * (week - weekday)
        y = 71 + 1.48 * week + 6.4 * weekday
        z = 54 * (count / peak) ** .62
        if count == peak:
            roof, left, right = '#F7FF70', '#A6B73E', '#DBEA51'
        elif count >= peak * .45:
            roof, left, right = '#FFFFFF', '#749FFF', '#B7D5FF'
        elif count:
            roof, left, right = '#A5EEFF', '#3988FA', '#6CC8FF'
        else:
            roof = '#395BDE' if not dark else '#3051BF'
        p = f'M{x:.2f} {y-z:.2f}'
        if count:
            parts.append(f'<path d="{p}l-7.9 -1.43v{z:.2f}l7.9 1.43z" fill="{left}"/>')
            parts.append(f'<path d="{p}l7.9 -6.1v{z:.2f}l-7.9 6.1z" fill="{right}"/>')
        parts.append(f'<path d="{p}l-7.9 -1.43 7.9 -6.1 7.9 1.43z" fill="{roof}"/>')
    return ''.join(parts)


def overview(d, name, user, dark, mobile):
    w, h = (510, 415) if mobile else (1040, 254)
    (blue, _, white, muted, rule, yellow), _, _ = palette(dark)
    title = f'{name} · Computational genomics'
    desc = (f'{d["year"]:,} contributions over the past year on {d["active"]} days. '
            f'Longest streak {d["streak"]} days. Each tile represents one day.')
    parts = canvas(w, h, title, desc)
    add = parts.append
    add(f'<rect width="{w}" height="{h}" rx="14" fill="{blue}"/>')
    add(f'<path d="{d["icons"][5]}" transform="translate(26 20) scale(1.32)" fill="{white}" fill-rule="evenodd"/>')
    add(label(56, 36, '@'+user, BODY, white))
    add(label(480, 36, 'Cambridge, UK', CAPTION, muted, anchor='end'))
    add(label(25, 86, name, NAME_SIZE, white, BOLD))
    add(label(27, 114, 'Computational genomics', BODY, yellow, BOLD))
    for i, line in enumerate(d['company'].split(' | ', 1)):
        add(label(27, 142+22*i, line, BODY, muted, limit=454))
    shift = 162 if mobile else 0
    add(f'<path d="M27 {182+shift}H482" stroke="{rule}"/>')
    for x, value, title in ((27, f'{d["year"]:,}', 'Contributions'), (197, d['active'], 'Active days'),
                            (344, str(d['streak'])+' days', 'Longest streak')):
        add(label(x, 211+shift, value, HEADING, white, BOLD))
        add(label(x, 234+shift, title, CAPTION, muted))
    transform = 'translate(8 178) scale(.98 .78)' if mobile else 'translate(519 7)'
    add(f'<g transform="{transform}">{skyline(d["daily"],dark)}</g>')
    start = d['asof'] - timedelta(days=len(d['daily'])-1)
    if not mobile:
        add(label(535, 234, start.strftime('%d %b %Y'), CAPTION, muted))
        add(label(1010, 234, d['asof'].strftime('%d %b %Y'), CAPTION, muted, anchor='end'))
    else:
        add(label(27, 318, 'Past year', CAPTION, muted))
    add('</svg>')
    return '\n'.join(parts)


def languages(rows, colors, count, dark, mobile):
    w, h = (510, 207) if mobile else (1040, 146)
    bg, edge, ink, dim, _, _, _ = palette(dark)[1]
    total = sum(size for _,_,size in rows)
    desc = ', '.join(f'{name} {size/total:.1%}' for name,_,size in rows)
    parts = canvas(w,h,'Languages by share of code added',desc)
    add = parts.append
    area = h - 45
    add(f'<rect x="1" y="1" width="{w-2}" height="{area-2}" rx="13" fill="{bg}" stroke="{edge}"/>')
    add(label(23,32,f'{count} languages',HEADING,ink,BOLD))
    add(label(w-23,31,'Code added · All time',CAPTION,dim,anchor='end'))
    x = 23
    for name, _, size in rows:
        width = (w - 46)*size/total
        add(f'<rect x="{x:.3f}" y="46" width="{width:.3f}" height="10" fill="{colors[name]}"/>')
        x += width
    if mobile:
        starts = [23,264]
    else:
        # Distribute the available space by the lengths of the displayed labels.
        weights = [len(name)*9+87 for name,_,_ in rows]
        extra = (w-46-sum(weights))/max(1,len(rows)-1)
        starts = [23 + sum(weights[:i])+i*extra for i in range(len(rows))]
    for i,(name,_,size) in enumerate(rows):
        x = starts[i%2] if mobile else starts[i]
        y = 82 + (i//2)*29 if mobile else 83
        add(f'<circle cx="{x+5}" cy="{y-6}" r="5" fill="{colors[name]}"/>')
        if mobile:
            add(label(x+18,y,name,BODY,ink,limit=148))
            add(label(x+218,y,f'{size/total:.1%}',BODY,ink,BOLD,'end'))
        else:
            add(f'<text x="{x+16}" y="{y}" font-size="{BODY}" fill="{ink}">{escape(name)}<tspan dx="6" font-weight="{BOLD}">{size/total:.1%}</tspan></text>')
    if not rows:
        add(label(23,83,'No qualifying additions yet.',BODY,dim))
    add(label(2,h-6,'Selected projects',HEADING,ink,BOLD))
    if not mobile:
        add(label(w-58,h-6,'Last push (UTC)',CAPTION,dim,anchor='end'))
    add('</svg>')
    return '\n'.join(parts)
