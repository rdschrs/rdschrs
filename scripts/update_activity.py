"""Render public contribution counts; never request repository or commit details."""
import json
import os
from pathlib import Path
import subprocess
from datetime import date, timedelta
from urllib.request import Request, urlopen

QUERY = '''query($user:String!){user(login:$user){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}'''
payload = {'query': QUERY, 'variables': {'user': 'rdschrs'}}
if os.environ.get('GH_TOKEN'):
    req=Request('https://api.github.com/graphql',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'rdschrs-profile'})
    with urlopen(req, timeout=30) as response:
        result=json.load(response)
else:
    result=json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+QUERY,'-f','user=rdschrs'],text=True))
if result.get('errors'):
    raise RuntimeError('GitHub contribution query failed')
cal=result['data']['user']['contributionsCollection']['contributionCalendar']
weeks=cal['weeks'];days=[d for w in weeks for d in w['contributionDays']]
counts={d['date']:d['contributionCount'] for d in days}
last=date.fromisoformat(days[-1]['date'])
cursor=last if counts[last.isoformat()] else last-timedelta(days=1)
current=0
while counts.get(cursor.isoformat(),0)>0:
    current+=1;cursor-=timedelta(days=1)
longest=run=0
for d in days:
    run=run+1 if d['contributionCount'] else 0;longest=max(longest,run)
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="295" viewBox="0 0 1000 295" role="img" aria-label="GitHub activity and streaks for the past twelve months">',
'<rect width="1000" height="295" rx="16" fill="#0d1117"/>',
'<rect x="1" y="1" width="998" height="293" rx="15" fill="none" stroke="#25434b"/>',
'<g font-family="ui-monospace,Consolas,monospace">',
'<text x="34" y="34" fill="#8b949e" font-size="13">BUILDING CONSISTENTLY · PUBLIC CONTRIBUTION ACTIVITY</text>']
for x,value,label in [(34,cal['totalContributions'],'contributions / past year'),(365,current,'current streak / days'),(690,longest,'longest streak / past year')]:
    parts.append(f'<text x="{x}" y="83" fill="#2dd4bf" font-size="34" font-weight="700">{value}</text>')
    parts.append(f'<text x="{x}" y="105" fill="#8b949e" font-size="13">{label}</text>')
maxcount=max(counts.values()) or 1
colors=['#17232b','#14524d','#17746a','#21a393','#2dd4bf']
for wi,w in enumerate(weeks):
    for d in w['contributionDays']:
        n=d['contributionCount'];level=0 if not n else max(1,min(4,round(n/maxcount*3)+1))
        x=34+wi*17;y=131+d['weekday']*17
        parts.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="3" fill="{colors[level]}"><title>{d["date"]}: {n} contributions</title></rect>')
parts.append(f'<text x="34" y="275" fill="#8b949e" font-size="11">Refreshed {last.isoformat()} · Real GitHub activity · No private repository details</text>')
parts.append('</g></svg>')
path=Path(__file__).resolve().parents[1]/'assets/activity.svg'
path.write_text('\n'.join(parts),encoding='utf-8')
print('Updated activity card from public contribution counts.')
