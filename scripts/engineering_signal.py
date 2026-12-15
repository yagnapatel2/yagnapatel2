#!/usr/bin/env python3
"""Render theme-aware engineering profile cards, optionally using GitHub GraphQL."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
LOGIN = 'yagnapatel2'
QUERY = '''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''


def fetch():
    token = os.environ.get('IMPACT_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        raise RuntimeError('Set IMPACT_TOKEN or GITHUB_TOKEN to refresh GitHub activity.')
    request = Request('https://api.github.com/graphql', data=json.dumps({'query': QUERY, 'variables': {'login': LOGIN}}).encode(), headers={'Authorization': 'Bearer '+token, 'Content-Type': 'application/json', 'User-Agent': 'engineering-signal'}, method='POST')
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError('GitHub GraphQL returned errors; previous SVGs were preserved.')
    cal = result['data']['user']['contributionsCollection']['contributionCalendar']
    return {'total': cal['totalContributions'], 'weeks': [sum(d['contributionCount'] for d in w['contributionDays']) for w in cal['weeks']][-12:], 'date': dt.datetime.now(dt.timezone.utc).date().isoformat(), 'source': 'GitHub API'}


def render(theme, activity, config):
    dark = theme == 'dark'
    bg, panel, line, fg, muted, accent, good = ('#0d1117','#161b22','#30363d','#e6edf3','#a4afbd','#58c9e8','#56d6a0') if dark else ('#ffffff','#f6f8fa','#d0d7de','#1f2328','#526172','#087c9a','#08783e')
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="350" viewBox="0 0 900 350" role="img" aria-label="Engineering Signal: GitHub activity, FinPilotAI results and NeuroSync research progress">', '<title>Engineering Signal — Yagna Patel</title>', f'<rect x="0.5" y="0.5" width="899" height="349" rx="14" fill="{bg}" stroke="{line}"/>']
    def rect(x,y,w,h,fill,stroke='none',r=8):
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')
    def text(x,y,t,size=13,color=None,weight=400,anchor='start',mono=False):
        family='ui-monospace, SFMono-Regular, Consolas, monospace' if mono else 'Arial, Helvetica, sans-serif'
        s.append(f'<text x="{x}" y="{y}" fill="{color or fg}" font-family="{family}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(t))}</text>')
    text(25,32,'ENGINEERING SIGNAL',12,accent,700,mono=True)
    text(25,59,'Research. Build. Validate.',25,fg,700)
    text(875,32,'YAGNA PATEL  /  AI & ML',11,muted,600,'end',True)
    text(875,57,'Evidence over decoration',12,muted,400,'end')
    rect(24,78,274,126,panel,line); rect(312,78,564,126,panel,line)
    text(40,100,'01 / GITHUB ACTIVITY',11,muted,700,mono=True)
    text(40,144,activity['total'],36,fg,700)
    text(40,164,'Contributions · past year',12,muted)
    weeks=activity.get('weeks',[])
    if weeks:
        peak=max(weeks+[1]);
        for i,v in enumerate(weeks):
            h=max(2,round(38*v/peak)); rect(168+i*9,151-h,6,h,accent if v else line,r=1)
        text(273,164,'12 weeks',9,muted,400,'end')
    text(40,188,activity['source']+' · '+activity['date'],10,muted,400,mono=True)
    text(328,100,'02 / FINPILOTAI  ·  COMPLETED TEAM PROJECT',11,muted,700,mono=True)
    for x,val,label in [(328,config['finpilot']['tests'],'Tests passed'),(507,config['finpilot']['tools'],'Analytical tools'),(686,config['finpilot']['transactions'],'Transactions')]:
        text(x,145,val,34,good if x==328 else fg,700); text(x,165,label,12,muted)
    text(328,188,'Project-reported results',10,muted,400,mono=True)
    rect(24,218,852,107,panel,line)
    text(40,242,'03 / NEUROSYNC  ·  INDEPENDENT RESEARCH',11,muted,700,mono=True)
    text(860,242,'SIX-MONTH ROADMAP',10,muted,400,'end',True)
    milestones=config['neurosync']; n=len(milestones)
    for i,item in enumerate(milestones):
        x=40+i*137; status=item['status']; c=good if status=='Complete' else accent if status=='In progress' else line
        rect(x,256,121,4,c,r=2)
        text(x,280,item['name'],12,fg,600)
        text(x,300,status,10,good if status=='Complete' else accent if status=='In progress' else muted,500)
    text(25,340,'Activity updates independently · project milestones maintained by author',10,muted)
    s.append('</svg>')
    return '\n'.join(s)+'\n'


def main():
    p=argparse.ArgumentParser(); p.add_argument('--live',action='store_true'); args=p.parse_args()
    config=json.loads((ROOT/'scripts'/'engineering_signal.json').read_text())
    activity=fetch() if args.live else config['snapshot']
    for theme in ['dark','light']:
        out=ROOT/'assets'/f'engineering-signal-{theme}.svg'; out.parent.mkdir(exist_ok=True); out.write_text(render(theme,activity,config))

if __name__=='__main__': main()
