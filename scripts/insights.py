"""Render the commit calendar and estimated language use from public repository history."""
from datetime import datetime, timezone, timedelta
from typography import CSS, HEADING, BODY, CAPTION, BOLD, label as svg_label
from pathlib import Path
import xml.etree.ElementTree as ET
from history import history, breakdown
from summary import languages
from palettes import palette

ROOT = Path(__file__).resolve().parents[1]


def metrics(days, stats, repos, today):
    series = [days[(today-timedelta(days=k)).isoformat()] for k in range(364,-1,-1)]
    best = streak = 0
    for n in series:
        streak = (streak+1) if n else 0
        best = max(best,streak)
    return dict(values=series, current=streak, best=best, repos=repos, today=today,
                total=breakdown(stats,''), recent=breakdown(stats,(today-timedelta(days=29)).isoformat()))


def human(n):
    return f'{n/1_000_000:.2f} MB' if n >= 1_000_000 else (f'{n/1000:.1f} KB' if n>=1000 else f'{n} B')


def groups(rows):
    if len(rows)<=6:
        return rows
    return rows[:5]+[('Other',sum(n for _,n,b in rows[5:]),sum(b for _,n,b in rows[5:]))]


def language_colors(d, dark):
    inks = palette(dark)[2]
    # Keep colours consistent between the overall and recent tables.
    choices = ([inks[0],inks[3],inks[6],inks[2],inks[5],"#BC9BFF","#5EC8A9","#FEB27B","#FF77B0","#A5B496"]
               if dark else [inks[0],inks[3],inks[6],inks[2],inks[5],"#8255BD","#087761","#AA521F","#BD416F","#576870"])
    names=list(dict.fromkeys(lang for key in ('total','recent') for lang,_,_ in groups(d[key][2]) if lang!='Other'))
    col=dict(zip(names,choices))
    col['Other']=inks[1]
    return col


def render(d, dark, mobile):
    w = 510 if mobile else 1040
    header, panel, inks = palette(dark)
    bg,edge,ink,dim,rule,accent,bar=panel
    blue,_,white,muted,grid,lime = header
    card_h = 511 if mobile else 283
    table_h = [169+30*max(1,len(groups(d[key][2]))) for key in ('total','recent')]
    h = card_h+32+sum(table_h) if mobile else card_h+16+max(table_h)
    values=d['values']
    def duration(n):
        return f"{n} day" if n == 1 else f"{n} days"
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<title>Public commit activity and language estimates</title>
<desc>Last 365 days through {d['today']}. Current streak {duration(d['current'])}, longest streak {duration(d['best'])}. Language use estimated from added source lines in {d['repos']} public repositories.</desc>
<style>{CSS}</style>''']
    add = out.append

    def txt(x, y, value, size=BODY, color=ink, weight=400, anchor="start"):
        add(svg_label(x, y, value, size, color, weight, anchor))

    def rect(x,y,width,height,c,radius=0,border="none"):
        add(f'<rect x="{x:.3f}" y="{y}" width="{width:.3f}" height="{height}" rx="{radius}" fill="{c}" stroke="{border}"/>')

    rect(0,0,w,card_h,blue,14)
    txt(26,39,"Commit activity",HEADING,white,BOLD)
    txt(483,38,"Public · 26 weeks",CAPTION,lime,400,"end")
    # Map each of the last 182 UTC dates to one tile, oldest at the back left.
    sample=values[-182:]
    peak=max(1,max(sample))
    add('<g transform="translate(0 -4) scale(1 .84)">')
    for pos,n in enumerate(sample):
        week,day=divmod(pos,7)
        x=123+(week-day)*13.7
        y=115+week*5+day*8
        elev=54*(n/peak)**.65 if n else 0
        if n==peak:
            top,left,right=lime,"#B0C23F","#DEEB52"
        elif n:
            top,left,right=("#FFFFFF","#7398ED","#AECFFF") if n>=peak*.45 else ("#9DDFFF","#3882F0","#5CB4FF")
        else:
            top="#3855CD" if not dark else "#2949B5"
        if n:
            add(f'<path d="M{x:.1f} {y-elev+6:.2f}l-13 -5v{elev:.2f}l13 5z" fill="{left}"/>')
            add(f'<path d="M{x:.1f} {y-elev+6:.2f}l13 -8v{elev:.2f}l-13 8z" fill="{right}"/>')
        add(f'<path d="M{x:.1f} {y-elev-7:.2f}l13 5 -13 8 -13 -5z" fill="{top}"/>')
    add('</g>')
    start=(d['today']-timedelta(days=181)).strftime('%d %b %Y')
    txt(27,261,start,CAPTION,muted)
    txt(483,261,d['today'].strftime('%d %b %Y'),CAPTION,muted,400,"end")
    if mobile:
        rect(27, 282, 456, 1, grid)
    add(f'<g transform="translate({27 if mobile else 535} {293 if mobile else 23})">')
    txt(0, 15, "Past 365 days", CAPTION, muted)
    txt(456, 15, f"{sum(values):,} commits", CAPTION, lime, BOLD, "end")
    for i,(label,first,a,second,b) in enumerate([
        ("Commit streaks", "Current",d['current'],"Best", d['best']),
        ("Commits per day","Highest",max(values),"Average", f"{sum(values)/len(values):.2f}")]):
        y = 51+i*78 if mobile else 64+i*86
        txt(0, y, label, HEADING, white, BOLD)
        for x,name,v in [(0,first,a),(245,second,b)]:
            txt(x, y+29, name, BODY, muted)
            txt(x+211, y+29, duration(v) if i == 0 else str(v), BODY, white, BOLD, "end")
        if not i:
            rect(0, y+45, 456, 1, grid)
    txt(0, 194 if mobile else 231, f"Non-merge commits in {d['repos']} public repos", CAPTION, muted)
    add('</g>')
    col = language_colors(d, dark)
    for i,(key,label) in enumerate([('total','Most used languages'),('recent','Recently used languages')]):
        commits,files,data=d[key]
        rows=groups(data)
        origin_y=card_h+16+(table_h[0]+16 if i and mobile else 0)
        add(f'<g transform="translate({530*i if not mobile else 0} {origin_y})">')
        rect(1,1,508,(table_h[i] if mobile else max(table_h))-2,bg,13,edge)
        txt(24,38,label,HEADING,ink,BOLD)
        txt(485,37,"All time" if i==0 else "30 days",CAPTION,dim,400,"end")
        total=sum(size for _,_,size in data)
        txt(24,68,f"{len(data)} languages  ·  {human(total)} added",BODY,ink)
        txt(24,91,f"Estimated from {files:,} file edits across {commits:,} commits",CAPTION,dim)
        x=24
        for name,_,size in rows:
            length=461*size/total
            rect(x,107,length,10,col[name])
            x+=length
        for x,name in [(24,'Language'),(281,'Lines'),(395,'Size'),(485,'Share')]:
            txt(x,144,name,CAPTION,dim,400,"start" if x==24 else "end")
        for j,(name,n,size) in enumerate(rows):
            y=173+j*30
            add(f'<circle cx="30" cy="{y-6}" r="5" fill="{col[name]}"/>')
            txt(44,y,name,BODY)
            txt(281,y,f"{n:,}",BODY,ink,400,"end")
            txt(395,y,human(size),BODY,ink,400,"end")
            txt(485,y,f"{size/total:.1%}",BODY,ink,BOLD,"end")
        if not rows:
            txt(24,173,"No qualifying additions in this period.",16,dim)
        add('</g>')
    return '\n'.join(out+['</svg>'])


if __name__ == '__main__':
    data=metrics(*history(), datetime.now(timezone.utc).date())
    outputs={}
    for dark in [False,True]:
        for mobile in [False,True]:
            name='insights'+('-mobile' if mobile else '')+('-dark' if dark else '')+'.svg'
            svg=render(data,dark,mobile)
            ET.fromstring(svg)
            outputs[name]=svg
            rows = data["total"][2]
            compact = languages(groups(rows), language_colors(data, dark), len(rows), dark, mobile)
            ET.fromstring(compact)
            outputs[name.replace("insights", "insights-summary")] = compact
    for name,svg in outputs.items():
        (ROOT/'assets'/name).write_text(svg,encoding='utf-8')
