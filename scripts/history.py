"""Aggregate public, attributable, default-branch commits. Never execute repository code."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
import json
import os
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

USER = 'EthanShenx'
CACHE = Path('.profile-cache')
EXTENSIONS = {
    'Python': 'py pyw pyi', 'R': 'r', 'R Markdown': 'rmd qmd', 'Jupyter Notebook': 'ipynb',
    'Shell': 'sh bash zsh', 'JavaScript': 'js jsx mjs cjs', 'TypeScript': 'ts tsx',
    'Swift': 'swift', 'Java': 'java', 'HTML': 'htm html', 'CSS': 'css scss sass less',
    'TeX': 'tex sty cls', 'C': 'c h', 'C++': 'cc cpp cxx hpp', 'Go': 'go', 'Rust': 'rs',
    'Ruby': 'rb', 'Perl': 'pl pm', 'SQL': 'sql', 'Julia': 'jl', 'PHP': 'php', 'Vue': 'vue',
    'Kotlin': 'kt kts', 'Dart': 'dart', 'C#': 'cs', 'MATLAB': 'm', 'Lua': 'lua',
    'Makefile': 'makefile', 'Dockerfile': 'dockerfile', 'Scala': 'scala', 'Vim Script': 'vim',
}
LANG = {suffix: name for name, exts in EXTENSIONS.items() for suffix in exts.split()}
SKIP = {'.git','node_modules','.venv','venv','vendor','_site','dist','build','.build',
        '.ipynb_checkpoints','site-packages','__pycache__','renv','_book','_vendor','third_party'}


def api(path):
    headers = {'User-Agent': 'EthanShenx-profile'}
    if os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urlopen(Request('https://api.github.com/'+path, headers=headers), timeout=40) as r:
        return json.load(r)


def pages(path):
    for page in range(1,101):
        rows = api(path + f'&per_page=100&page={page}')
        yield from rows
        if len(rows) < 100:
            return
    raise ValueError('Unexpected page count')


def source(path):
    if SKIP.intersection(path.lower().split('/')) or '.min.' in path.lower():
        return None
    return LANG.get(path.lower().split('/')[-1].split('.')[-1])


def collect(repo, head, work):
    # Ask GitHub for attribution rather than comparing names or exposing email addresses.
    head = quote(head, safe='')
    hashes = {r['sha'] for r in pages(f'repos/{USER}/{repo}/commits?sha={head}&author={USER}')}
    if not hashes:
        return {}
    def git(*args, **kwargs):
        return check_output(['git',*args], cwd=work, timeout=180, **kwargs)
    git('clone','-q','--bare','--single-branch','--no-tags','--filter=blob:limit=4000001',
        f'https://github.com/{USER}/{repo}.git','.')
    raw = git('log','--format=@%H %at','--raw','--no-abbrev','--no-renames','--no-merges','HEAD')
    changes = {}
    for row in raw.decode(errors='replace').splitlines():
        if row.startswith('@'):
            sha, stamp = row[1:].split()
            selected = sha in hashes
            if selected:
                changes[sha] = [time.strftime('%Y-%m-%d',time.gmtime(int(stamp))), []]
        elif row.startswith(':') and selected:
            meta, path = row.split('\t',1)
            _, mode, old, new, status = meta.split()
            lang = source(path)
            if not lang or not mode.startswith('100') or status == 'D':
                continue
            changes[sha][1].append((lang,old,new))
    # Enumerate local blobs once. Do not lazily retrieve large files excluded by the filter.
    objects = git('cat-file','--batch-all-objects','--unordered','--batch-check=%(objectname) %(objectsize)')
    available = {oid for oid,size in (line.split() for line in objects.decode().splitlines())
                 if int(size) <= 4_000_000}
    @lru_cache(maxsize=16)
    def lines(oid, lang):
        if oid not in available:
            return Counter()
        raw = git('cat-file','blob',oid)
        if b'\0' in raw or raw.startswith(b'version https://git-lfs.'):
            return Counter()
        if lang == 'Jupyter Notebook':
            try:
                cells = json.loads(raw)['cells']
                raw = '\n'.join(''.join(c['source']) for c in cells if c.get('cell_type')=='code').encode()
            except (ValueError,KeyError,TypeError,AttributeError):
                return Counter()
        return Counter(x for x in raw.splitlines() if x.strip() and len(x)<4000)
    days = {}
    for day, files in changes.values():
        daily = days.setdefault(day,[0,0,{}])
        daily[0] += 1
        for lang,old,new in files:
            if new not in available or (old.strip('0') and old not in available):
                continue
            added = lines(new,lang) - lines(old,lang)
            if added:
                daily[1] += 1
                sums = daily[2].setdefault(lang,[0,0])
                sums[0] += sum(added.values())
                sums[1] += sum((1+len(row))*n for row,n in added.items())
    return days


def history():
    CACHE.mkdir(exist_ok=True)
    days, repos = Counter(), 0
    stats = []
    for repo in pages(f'users/{USER}/repos?type=owner&sort=pushed'):
        name = repo['name']
        if repo['private'] or repo['fork'] or repo['size']==0:
            continue
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', name):
            raise ValueError('Invalid repository name')
        # Cache only daily aggregates, never downloaded code or author identifiers.
        cache = CACHE/(name+'.json')
        key = [repo['id'],repo['pushed_at'],repo['default_branch']]
        entry = json.loads(cache.read_text()) if cache.exists() else {}
        if entry.get('key') != key:
            print('Reading public history for',name,flush=True)
            with TemporaryDirectory() as work:
                entry = dict(key=key, data=collect(name,repo['default_branch'],work))
            cache.write_text(json.dumps(entry))
        if entry['data']:
            repos += 1
            for day, (count, edits, changes) in entry['data'].items():
                days[day] += count
                stats.append((day,count,edits,changes))
    if not days:
        raise ValueError('No public commit history')
    return days, stats, repos


def breakdown(stats, cutoff):
    counts, sizes = Counter(), Counter()
    commits = edits = 0
    for day, n, files, changes in stats:
        if day >= cutoff:
            commits += n
            edits += files
            for lang, (lines, size) in changes.items():
                counts[lang] += lines
                sizes[lang] += size
    return commits, edits, [(k,counts[k],s) for k,s in sizes.most_common()]


if __name__ == '__main__':
    days, stats, repos = history()
    print(repos, sum(days.values()), breakdown(stats,''))
