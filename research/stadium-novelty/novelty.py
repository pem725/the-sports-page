"""Does a new ballpark's crowd bump last? Every MLB park opened 1989-2023, from the Lahman
tables (HomeGames, Parks, Teams; exported from the R Lahman package to
~/.cache/sports-page/stadium/). Attendance per opening, against the franchise's own seasons,
with each season's league-wide level and the team's winning (this year and last) held fixed.
2020 and 2021 are dropped (no or limited fans). Built 2026-12-30 for the editor's ROI series,
first test: the Royals' projection of a 20% bump held for 30 years."""
import csv, math, json, sys
import numpy as np
from collections import defaultdict
D = '/home/pem725/.cache/sports-page/stadium/'
H = list(csv.DictReader(open(D + 'HomeGames.csv')))
T = {(int(r['yearID']), r['teamID']): r for r in csv.DictReader(open(D + 'Teams.csv'))}
PN = {r['park.key']: r['park.name'] for r in csv.DictReader(open(D + 'Parks.csv'))}
first = defaultdict(lambda: 9999)
for r in H:
    first[r['park.key']] = min(first[r['park.key']], int(r['year.key']))
ty = defaultdict(lambda: dict(att=0.0, op=0, parks=defaultdict(int)))
for r in H:
    y = int(r['year.key']); k = (y, r['team.key']); d = ty[k]
    d['att'] += float(r['attendance'] or 0); d['op'] += int(r['openings'] or 0) or int(r['games'] or 0)
    d['parks'][r['park.key']] += int(r['games'] or 0)
rows = {}
for (y, t), d in ty.items():
    if (y, t) not in T or d['op'] == 0 or d['att'] == 0: continue
    tm = T[(y, t)]; w, l = int(tm['W']), int(tm['L'])
    rows[(y, tm['franchID'])] = dict(y=y, fr=tm['franchID'], team=tm['name'], park=max(d['parks'], key=d['parks'].get),
                                     apg=d['att'] / d['op'], wp=w / (w + l))
# new-park events: main park changes to a park first used that year (built, not borrowed)
events = []
for (y, fr), r in sorted(rows.items()):
    prev = rows.get((y - 1, fr))
    if prev and prev['park'] != r['park'] and first[r['park']] >= y - 1 and 1989 <= y <= 2023:
        if (y + 1, fr) in rows and rows[(y + 1, fr)]['park'] == r['park']:
            events.append((fr, y, r['park'], r['team']))
# tidy: drop a park whose first year was a partial borrowed season by another team
ev = {}
for fr, y, p, t in events:
    ev.setdefault(fr, []).append((y, p, t))
KMAX, PRE = 12, 3
def since(fr, y):
    best = None
    for oy, p, t in ev.get(fr, []):
        if oy - PRE <= y <= oy + KMAX and rows.get((y, fr), {}).get('park') in (p, None) or (oy - PRE <= y < oy):
            k = y - oy
            if -PRE <= k <= KMAX and (best is None or abs(k) < abs(best)): best = k
    return best
data = []
for (y, fr), r in rows.items():
    if y < 1985 or y in (2020, 2021): continue
    lag = rows.get((y - 1, fr))
    if not lag: continue
    data.append(dict(y=y, fr=fr, ly=math.log(r['apg']), wp=r['wp'], wpl=lag['wp'], k=since(fr, y)))
years = sorted({d['y'] for d in data}); frs = sorted({d['fr'] for d in data})
ks = list(range(-PRE, KMAX + 1)); ks.remove(-1)   # the last old-park season is the baseline
def design(rows_):
    X = []
    for d in rows_:
        x = [1.0, d['wp'], d['wpl']] + [1.0 * (d['y'] == yy) for yy in years[1:]] + [1.0 * (d['fr'] == f) for f in frs[1:]] \
            + [1.0 * (d['k'] == k) for k in ks]
        X.append(x)
    return np.array(X), np.array([d['ly'] for d in rows_])
def fit(rows_):
    X, yv = design(rows_); b = np.linalg.lstsq(X, yv, rcond=None)[0]
    return b[-len(ks):], b[1:3]
bk, bw = fit(data)
rng = np.random.default_rng(1229); B = []
byf = defaultdict(list)
for d in data: byf[d['fr']].append(d)
for _ in range(300):   # cluster bootstrap by franchise
    pick = rng.choice(frs, len(frs)); s = []
    for i, f in enumerate(pick):
        s += [dict(d, fr=f"{f}#{i}") for d in byf[f]]
    frs_b = sorted({d['fr'] for d in s}); frs_save = frs[:]; frs[:] = frs_b
    try: B.append(fit(s)[0])
    except Exception: pass
    frs[:] = frs_save
B = np.array(B)
pct = lambda v: 100 * (math.exp(v) - 1)
out = dict(n_parks=len(events), parks=[(t, y, PN.get(p, p)) for fr, y, p, t in events], n_seasons=len(data),
           win_effect=[float(x) for x in bw], curve=[])
for i, k in enumerate(ks):
    lo, hi = np.percentile(B[:, i], [2.5, 97.5])
    out['curve'].append(dict(k=k, pct=round(pct(bk[i]), 1), lo=round(pct(lo), 1), hi=round(pct(hi), 1)))
# raw, no controls: mean log change vs the last old-park season
raw = defaultdict(list)
for fr, y, p, t in events:
    base = rows.get((y - 1, fr))
    for k in range(0, KMAX + 1):
        r = rows.get((y + k, fr))
        if r and r['park'] == p and (y + k) not in (2020, 2021): raw[k].append(math.log(r['apg'] / base['apg']))
out['raw'] = [dict(k=k, n=len(v), pct=round(pct(np.mean(v)), 1)) for k, v in sorted(raw.items())]
json.dump(out, open('/home/pem725/GitTemp/the-sports-page/research/stadium-novelty/novelty.json', 'w'), indent=1)
print('parks', len(events)); [print(' ', x) for x in out['parks']]
print('seasons', len(data), 'win% effect (this yr, last yr) on log attendance:', [round(x, 2) for x in bw])
print('k   adjusted % (95%)            raw % (n)')
rawd = {r['k']: r for r in out['raw']}
for c in out['curve']:
    r = rawd.get(c['k'], {})
    print(f"{c['k']:>3} {c['pct']:+6.1f} ({c['lo']:+.1f} to {c['hi']:+.1f})   {r.get('pct','')} ({r.get('n','')})")
# counts the piece prints: parks at least 20% (and at all) above their last old-park season, by year
out['counts'] = []
for k in range(0, KMAX + 1):
    n = up20 = up0 = 0
    for fr, y, p, t in events:
        b, r = rows.get((y - 1, fr)), rows.get((y + k, fr))
        if r and r['park'] == p and (y + k) not in (2020, 2021):
            ch = r['apg'] / b['apg'] - 1; n += 1; up20 += ch >= .20; up0 += ch > 0
    out['counts'].append(dict(k=k, n=n, up20=up20, up0=up0))
json.dump(out, open('/home/pem725/GitTemp/the-sports-page/research/stadium-novelty/novelty.json', 'w'), indent=1)
