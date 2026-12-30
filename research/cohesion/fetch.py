"""Pull CFBD returning production, 2016-2025: one call a season (10 calls, editor-approved 2026-12-30).
Raw files stay in ~/.cache/sports-page/cfbd/returning/, never in the repo. Prints the quota left."""
import json, os, sys, urllib.request
C = os.path.expanduser('~/.cache/sports-page/cfbd/returning/'); os.makedirs(C, exist_ok=True)
for y in range(2016, 2026):
    f = f'{C}{y}.json'
    if os.path.exists(f): continue
    r = urllib.request.Request(f'https://api.collegefootballdata.com/player/returning?year={y}',
        headers={'Authorization': 'Bearer ' + os.environ['CFBD_KEY'], 'Accept': 'application/json'})
    with urllib.request.urlopen(r, timeout=60) as resp:
        data = json.load(resp); left = resp.headers.get('X-CallLimit-Remaining')
    json.dump(data, open(f, 'w')); print(y, len(data), 'teams; calls left:', left)
    if left is not None and int(left) < 200: sys.exit('quota low, stopping')
