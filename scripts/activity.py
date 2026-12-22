"""Only public GitHub data. No token or credentials required."""
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import sys
from urllib.request import Request, urlopen

PROJECTS = {
    "DensiCell": ("Map cell density and spatial variation", "in microscopy images."),
    "scDECODE": ("Compare how cells respond to disease", "across species."),
    "BenchPlot": ("Compare methods across multiple", "metrics in one R figure."),
}


def public(url, name):
    if len(sys.argv) == 2:
        return (Path(sys.argv[1]) / name).read_text(encoding="utf-8")
    with urlopen(Request(url, headers={"User-Agent": "EthanShenx-profile"}), timeout=25) as response:
        return response.read(4_000_000).decode("utf-8")


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.days, self.target = {}, {}, None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields:
            self.ids[fields["id"]] = date.fromisoformat(fields["data-date"])
        if tag == "tool-tip":
            self.target = fields.get("for")

    def handle_data(self, data):
        if self.target in self.ids:
            match = re.match(r"(No|[\d,]+) contributions? on ", data.strip())
            if match:
                count = match.group(1).replace(",", "")
                self.days[self.ids[self.target]] = 0 if count == "No" else int(count)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.target = None


def activity(user):
    raw = public(f"https://github.com/users/{user}/contributions", "calendar.html")
    calendar = Calendar()
    calendar.feed(raw)
    dates = sorted(calendar.days)
    if not 364 <= len(dates) <= 372 or (dates[-1]-dates[0]).days != len(dates)-1:
        raise ValueError("Calendar missing days")
    values = [calendar.days[day] for day in dates]
    count = re.search(r"([\d,]+)\s+contributions?\s+in the last year", raw)
    if not count or sum(values) != int(count.group(1).replace(",", "")):
        raise ValueError("Daily contribution counts do not match GitHub's displayed year")
    longest = streak = 0
    for v in values:
        streak = streak + 1 if v else 0
        longest = max(longest, streak)
    projects = {}
    for page in range(1, 6):
        url = f"https://api.github.com/users/{user}/repos?type=owner&sort=pushed&per_page=100&page={page}"
        repos = json.loads(public(url, "public.json" if page == 1 else f"page{page}.json"))
        for r in repos:
            if r["name"] in PROJECTS and not r["private"]:
                projects[r["name"]] = date.fromisoformat(r["pushed_at"][:10])
        if len(projects) == len(PROJECTS) or len(repos) < 100:
            break
    if set(projects) != set(PROJECTS):
        raise ValueError("A selected repository is no longer listed publicly")
    return dict(year=sum(values), active=sum(v>0 for v in values), best=max(values),
                streak=longest, recent=values[-30:], previous=sum(values[-60:-30]),
                asof=dates[-1], projects=projects)
