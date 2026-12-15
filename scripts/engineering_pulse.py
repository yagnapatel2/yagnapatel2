#!/usr/bin/env python3
"""Generate a theme-aware animated GitHub activity heatmap."""
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''


def fetch():
    token = os.environ.get('IMPACT_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        raise RuntimeError('GitHub token is required')
    login = os.environ.get('GITHUB_REPOSITORY_OWNER', 'yagnapatel2')
    req = Request('https://api.github.com/graphql',
                  data=json.dumps({'query': QUERY, 'variables': {'login': login}}).encode(),
                  headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'User-Agent': 'engineering-pulse'}, method='POST')
    with urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError('GitHub GraphQL returned errors; previous SVGs preserved')
    return result['data']['user']['contributionsCollection']['contributionCalendar']


def render(calendar, dark):
    bg, line, fg, muted, accent, palette = (
        '#0d1117', '#30363d', '#e6edf3', '#a4afbd', '#58c9e8', ['#21262d','#164e63','#0e7490','#0891b2','#67e8f9']
    ) if dark else (
        '#ffffff', '#d0d7de', '#1f2328', '#526172', '#087c9a', ['#eaeef2','#c3e9f3','#70c6dc','#238eab','#086681']
    )
    weeks = calendar['weeks']
    counts = [d['contributionCount'] for w in weeks for d in w['contributionDays']]
    peak = max(counts, default=0)
    step = min(15, 820 / max(len(weeks), 1))
    size = step - 3
    left, top = 48, 90
    width = len(weeks) * step
    right = left + width
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="232" viewBox="0 0 900 232" role="img" aria-label="Engineering Pulse: daily GitHub contribution history">',
           '<title>Engineering Pulse — GitHub activity</title>',
           f'<rect x="0.5" y="0.5" width="899" height="231" rx="14" fill="{bg}" stroke="{line}"/>',
           '<defs>', f'<clipPath id="grid"><rect x="{left}" y="{top}" width="{width}" height="{7*step}"/></clipPath>',
           f'<linearGradient id="sweep"><stop offset="0" stop-color="{accent}" stop-opacity="0"/><stop offset="0.75" stop-color="{accent}" stop-opacity="0.12"/><stop offset="1" stop-color="{accent}" stop-opacity="0.38"/></linearGradient>', '</defs>',
           '<style>@media (prefers-reduced-motion: reduce) { .scan { display: none; } }</style>']
    def txt(x,y,s,sz=12,color=None,weight=400,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{sz}" font-weight="{weight}" fill="{color or fg}" text-anchor="{anchor}">{escape(str(s))}</text>')
    txt(25,27,'ENGINEERING PULSE',12,accent,700)
    txt(25,53,'Contribution intelligence',23,fg,700)
    txt(875,30,calendar['totalContributions'],24,fg,700,'end')
    txt(875,48,'Contributions · past year',11,muted,400,'end')
    last_month = None
    last_label_x = -100
    for col, week in enumerate(weeks):
        x = left + col*step
        for day in week['contributionDays']:
            date = dt.date.fromisoformat(day['date'])
            row = (date.weekday()+1)%7
            n = day['contributionCount']
            level = 0 if not n else min(4, max(1, (4*n+max(peak,1)-1)//max(peak,1)))
            out.append(f'<rect x="{x:.2f}" y="{top+row*step:.2f}" width="{size:.2f}" height="{size:.2f}" rx="2" fill="{palette[level]}"><title>{date.isoformat()}: {n} contributions</title></rect>')
            month = (date.year,date.month)
            if month != last_month:
                if x-last_label_x >= 34 and x < 855:
                    txt(x,80,date.strftime('%b'),10,muted)
                    last_label_x=x
                last_month=month
    for row,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
        txt(39,top+row*step+size-2,label,10,muted,400,'end')
    out.append(f'<g class="scan" clip-path="url(#grid)" pointer-events="none"><rect x="{left-90}" y="{top}" width="90" height="{7*step}" fill="url(#sweep)"><animate attributeName="x" from="{left-90}" to="{right}" dur="12s" repeatCount="indefinite"/></rect></g>')
    txt(25,218,'GitHub API · '+dt.datetime.now(dt.timezone.utc).date().isoformat(),10,muted)
    txt(700,218,'Less',10,muted)
    for i,color in enumerate(palette):
        out.append(f'<rect x="{730+i*19}" y="208" width="13" height="13" rx="2" fill="{color}"/>')
    txt(875,218,'More',10,muted,400,'end')
    out.append('</svg>')
    return '\n'.join(out)+'\n'


def main():
    calendar = fetch()
    assets = ROOT/'assets'
    assets.mkdir(exist_ok=True)
    for theme in ('dark','light'):
        (assets/f'engineering-pulse-{theme}.svg').write_text(render(calendar,theme=='dark'),encoding='utf-8')


if __name__ == '__main__':
    main()
