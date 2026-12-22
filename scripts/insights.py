"""Render the commit calendar and estimated language use from public repository history."""
from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from history import history, breakdown
from palettes import palette

ROOT = Path(__file__).resolve().parents[1]
TITLES = json.loads((ROOT / "scripts/impact-titles.json").read_text())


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


def render(d, dark, mobile):
    w = 510 if mobile else 1040
    header, panel, inks = palette(dark)
    bg,edge,ink,dim,rule,accent,bar=panel
    blue,_,white,muted,grid,lime = header
    card_h = 607 if mobile else 342
    table_h = [202+35*max(1,len(groups(d[key][2]))) for key in ('total','recent')]
    h = card_h+40+sum(table_h) if mobile else card_h+20+max(table_h)
    values=d['values']
    def duration(n):
        return f"{n} day" if n == 1 else f"{n} days"
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<title>Public commit activity and language estimates</title>
<desc>Last 365 days through {d['today']}. Current streak {duration(d['current'])}, longest streak {duration(d['best'])}. Language use estimated from added source lines in {d['repos']} public repositories.</desc>
<style>text {{font-family:"Helvetica Neue",Arial,sans-serif;font-variant-numeric:tabular-nums}}</style>''']
    add = out.append

    def txt(x,y,s,size=18,c=ink,bold=400,align="start",mono=False):
        font=' style="font-family:Menlo,monospace"' if mono else ''
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{bold}" text-anchor="{align}"{font}>{escape(str(s))}</text>')

    def title(x,y,s,size=27,c=ink):
        add(f'<g transform="translate({x} {y}) scale({size/100})" fill="{c}"><title>{s}</title><path d="{TITLES[s]}"/></g>')

    def rect(x,y,width,height,c,radius=0,border="none"):
        add(f'<rect x="{x:.3f}" y="{y}" width="{width:.3f}" height="{height}" rx="{radius}" fill="{c}" stroke="{border}"/>')

    rect(0,0,w,card_h,blue,14)
    title(28,46,"Commit Activity",30,white)
    txt(483,44,"PUBLIC  /  26 WEEKS",16,lime,400,"end",True)
    # Map each of the last 182 UTC dates to one tile, oldest at the back left.
    sample=values[-182:]
    peak=max(1,max(sample))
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
    start=(d['today']-timedelta(days=181)).strftime('%d %b %Y')
    txt(28,310,start,15,muted,400,"start",True)
    txt(482,310,d['today'].strftime('%d %b %Y'),15,muted,400,"end",True)
    add(f'<g transform="translate({28 if mobile else 546} {337 if mobile else 33})">')
    txt(0,14,"PAST 365 DAYS",16,lime,400,"start",True)
    txt(449,14,f"{sum(values):,} commits",17,white,500,"end")
    for i,(label,first,a,second,b) in enumerate([
        ("Commit Streaks", "Current",d['current'],"Best", d['best']),
        ("Commits per Day","Highest",max(values),"Average", f"{sum(values)/len(values):.2f}")]):
        y=64+i*108
        title(0,y,label,26,white)
        for x,name,v in [(0,first,a),(237,second,b)]:
            txt(x,y+37,name,18,muted)
            unit=(' day' if v==1 else ' days') if i==0 else ''
            txt(x+211,y+37,f"{v}{unit}",21,white,700,"end")
        if not i:
            rect(0,y+59,448,1,grid)
    txt(0,251, f"Non-merge commits in {d['repos']} public repos",16,muted)
    add('</g>')
    # Keep colours consistent between the overall and recent tables.
    choices = ([inks[0],inks[3],inks[6],inks[2],inks[5],"#BC9BFF","#5EC8A9","#FEB27B","#FF77B0","#A5B496"]
               if dark else [inks[0],inks[3],inks[6],inks[2],inks[5],"#8255BD","#087761","#AA521F","#BD416F","#576870"])
    names=list(dict.fromkeys(lang for key in ('total','recent') for lang,_,_ in groups(d[key][2]) if lang!='Other'))
    col=dict(zip(names,choices))
    col['Other']=inks[1]
    for i,(key,label) in enumerate([('total','Most Used Languages'),('recent','Recently Used Languages')]):
        commits,files,data=d[key]
        rows=groups(data)
        origin_y=card_h+20+(table_h[0]+20 if i and mobile else 0)
        add(f'<g transform="translate({530*i if not mobile else 0} {origin_y})">')
        rect(1,1,508,(table_h[i] if mobile else max(table_h))-2,bg,13,edge)
        title(23,45,label,26)
        txt(485,43,"ALL TIME" if i==0 else "30 DAYS",15,dim,400,"end",True)
        total=sum(size for _,_,size in data)
        txt(24,80,f"{len(data)} languages  ·  {human(total)} added",19,ink,600)
        txt(24,108,f"Estimated from {files:,} file edits across {commits:,} commits",16,dim)
        x=24
        for name,_,size in rows:
            length=461*size/total
            rect(x,129,length,12,col[name])
            x+=length
        for x,name in [(24,'LANGUAGE'),(281,'LINES'),(395,'SIZE'),(485,'SHARE')]:
            txt(x,174,name,14,dim,400,"start" if x==24 else "end",True)
        for j,(name,n,size) in enumerate(rows):
            y=205+j*35
            add(f'<circle cx="30" cy="{y-6}" r="6" fill="{col[name]}"/>')
            txt(44,y,name,17)
            txt(281,y,f"{n:,}",17,ink,400,"end")
            txt(395,y,human(size),17,ink,400,"end")
            txt(485,y,f"{size/total:.1%}",17,ink,600,"end")
        if not rows:
            txt(24,205,"No qualifying additions in this period.",16,dim)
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
    for name,svg in outputs.items():
        (ROOT/'assets'/name).write_text(svg,encoding='utf-8')
