"""Many variables at once: which team stats, taken together, forecast a college football game?
Reads the CFBD team box-score cache (~/.cache/sports-page/cfbd/gt/). Every feature is built only
from games played BEFORE the game being forecast. Trained on 2025, tested on 2026 (walk forward)
and on bowl and playoff games. No betting lines anywhere: this is the team, not the crowd."""
import json, glob, math, sys
import numpy as np
from collections import defaultdict
C = '/home/pem725/.cache/sports-page/cfbd/gt/'
FEATS = ['mov', 'ypp', 'to', 'third', 'sack', 'pen', 'sos']
LABEL = {'mov': 'points margin a game', 'ypp': 'net yards a play', 'to': 'turnover margin a game',
         'third': 'net third-down rate', 'sack': 'net sacks a game', 'pen': 'penalty yards a game (fewer = +)',
         'sos': "opponents' net yards a play"}

def st(t): return {x['category']: x['stat'] for x in t['stats']}
def box(t):
    s = st(t); ca = s.get('completionAttempts', '0-0').split('-'); d3 = s.get('thirdDownEff', '0-0').split('-')
    pen = s.get('totalPenaltiesYards', '0-0').split('-')
    f = lambda k: float(s.get(k, 0) or 0)
    return dict(pl=f('rushingAttempts') + float(ca[1] or 0), yd=f('totalYards'), to=f('turnovers'),
                c3=float(d3[0] or 0), a3=float(d3[1] or 0), sk=f('sacks'), peny=float(pen[1] or 0) if len(pen) > 1 else 0.0,
                pts=float(t['points'] or 0))

def load(year):
    G = []
    for f in sorted(glob.glob(f'{C}games_teams_{year}_*.json')):
        wk = 20 if f.endswith('_post.json') else int(f.split('_w')[-1][:-5])
        for g in json.load(open(f)):
            if len(g.get('teams', [])) != 2: continue
            a, b = g['teams']
            try: A, B = box(a), box(b)
            except Exception: continue
            if A['pl'] < 20 or B['pl'] < 20: continue
            G.append(dict(id=g['id'], wk=wk, post=wk == 20, a=a['team'], b=b['team'],
                          ha=a['homeAway'], A=A, B=B))
    cnt = defaultdict(int)
    for g in G:
        if not g['post']: cnt[g['a']] += 1; cnt[g['b']] += 1
    fbs = {t for t, n in cnt.items() if n >= 8}
    return [g for g in G if g['a'] in fbs and g['b'] in fbs]

def profile(rows):
    s = defaultdict(float)
    for me, op in rows:
        s['pl'] += me['pl']; s['yd'] += me['yd']; s['dpl'] += op['pl']; s['dyd'] += op['yd']
        s['give'] += me['to']; s['take'] += op['to']; s['c3'] += me['c3']; s['a3'] += me['a3']
        s['c3a'] += op['c3']; s['a3a'] += op['a3']; s['sk'] += me['sk']; s['ska'] += op['sk']
        s['pen'] += me['peny']; s['m'] += me['pts'] - op['pts']
    n = len(rows)
    return dict(mov=s['m'] / n, ypp=s['yd'] / s['pl'] - s['dyd'] / s['dpl'], to=(s['take'] - s['give']) / n,
                third=s['c3'] / max(1, s['a3']) - s['c3a'] / max(1, s['a3a']), sack=(s['sk'] - s['ska']) / n,
                pen=-s['pen'] / n)

def season_rows(year, min_prior=4):
    """One row per game: feature differences (team a minus team b), home flag, margin."""
    G = sorted(load(year), key=lambda g: g['wk'])
    hist = defaultdict(list)   # team -> [(wk, me, op, opp)]
    out = []
    for wk in sorted({g['wk'] for g in G}):
        prof = {t: profile([(m, o) for _, m, o, _ in h]) for t, h in hist.items() if len(h) >= min_prior}
        for t in prof:  # strength of schedule: mean net ypp of opponents faced, from their own records so far
            opps = [o for _, _, _, o in hist[t] if o in prof]
            prof[t]['sos'] = float(np.mean([prof[o]['ypp'] for o in opps])) if opps else 0.0
        for g in [g for g in G if g['wk'] == wk]:
            if g['a'] in prof and g['b'] in prof:
                pa, pb = prof[g['a']], prof[g['b']]
                home = 0 if g['post'] and g['ha'] != 'home' else (1 if g['ha'] == 'home' else -1)
                if g['post'] and g['a'] in ('Notre Dame',): pass
                out.append(dict(year=year, wk=wk, post=g['post'], a=g['a'], b=g['b'], id=g['id'],
                                x={k: pa[k] - pb[k] for k in FEATS}, home=home, y=g['A']['pts'] - g['B']['pts']))
        for g in [g for g in G if g['wk'] == wk]:
            hist[g['a']].append((wk, g['A'], g['B'], g['b'])); hist[g['b']].append((wk, g['B'], g['A'], g['a']))
    final = {t: profile([(m, o) for _, m, o, _ in h]) for t, h in hist.items() if len(h) >= min_prior}
    for t in final:
        opps = [o for _, _, _, o in hist[t] if o in final]
        final[t]['sos'] = float(np.mean([final[o]['ypp'] for o in opps])) if opps else 0.0
    return out, final

def X(rows, feats, inter=False):
    M = [[r['x'][k] for k in feats] + [r['home']] + ([r['x']['ypp'] * r['x']['to']] if inter else []) for r in rows]
    return np.array(M, float)

class Ridge:
    def __init__(self, lam=1.0): self.lam = lam
    def fit(self, Xm, y):
        self.mu, self.sd = Xm.mean(0), Xm.std(0) + 1e-9; Z = (Xm - self.mu) / self.sd
        k = Z.shape[1]; self.b = np.linalg.solve(Z.T @ Z + self.lam * np.eye(k), Z.T @ y)  # no intercept: symmetric diffs
        self.sig = float(np.std(y - Z @ self.b)); return self
    def pred(self, Xm): return ((Xm - self.mu) / self.sd) @ self.b
    def prob(self, Xm): return np.array([0.5 * (1 + math.erf(v / (self.sig * math.sqrt(2)))) for v in self.pred(Xm)])

def score(m, rows, feats, inter=False):
    Xm = X(rows, feats, inter); y = np.array([r['y'] for r in rows]); p = m.prob(Xm); w = (y > 0).astype(float)
    keep = y != 0
    return dict(n=int(keep.sum()), right=int(((p > .5) == (y > 0))[keep].sum()),
                brier=float(np.mean((p - w)[keep] ** 2)), mae=float(np.mean(np.abs(m.pred(Xm) - y))))

if __name__ == '__main__':
    tr, _ = season_rows(2025); te, final26 = season_rows(2026)
    trR = [r for r in tr if not r['post']]
    tests = {'2026 regular season': [r for r in te if not r['post']],
             'bowls and playoff, 2025-26 + 2026-27 so far': [r for r in tr if r['post']] + [r for r in te if r['post']]}
    models = {'points margin only': ['mov'], 'net yards a play only': ['ypp'], 'yards a play + turnovers': ['ypp', 'to'],
              'all seven': FEATS}
    print(f'train: {len(trR)} games of 2025')
    res = {}
    for name, fs in models.items():
        m = Ridge().fit(X(trR, fs), np.array([r['y'] for r in trR]))
        res[name] = {t: score(m, rows, fs) for t, rows in tests.items()}
        print(f'{name:28s}', '  '.join(f"{t[:4]}: {v['right']}/{v['n']} brier {v['brier']:.3f} mae {v['mae']:.1f}" for t, v in res[name].items()))
    m = Ridge().fit(X(trR, FEATS, True), np.array([r['y'] for r in trR]))
    print(f'{"all seven + ypp x turnovers":28s}', '  '.join(f"{t[:4]}: {v['right']}/{v['n']} brier {v['brier']:.3f}" for t, v in
          {t: score(m, rows, FEATS, True) for t, rows in tests.items()}.items()))
    full = Ridge().fit(X(trR, FEATS), np.array([r['y'] for r in trR]))
    print('\nstandardized weights (points of margin per 1 sd), trained on 2025:')
    for k, b in zip(FEATS + ['home'], full.b): print(f'  {LABEL.get(k, k):34s} {b:+.1f}')
    print('\ndrop one (refit without it), 2026 regular season:')
    base = score(full, tests['2026 regular season'], FEATS)
    for k in FEATS:
        fs = [f for f in FEATS if f != k]; m = Ridge().fit(X(trR, fs), np.array([r['y'] for r in trR]))
        s = score(m, tests['2026 regular season'], fs)
        print(f'  without {LABEL[k]:34s} right {s["right"] - base["right"]:+d}  brier {s["brier"] - base["brier"]:+.4f}')
    json.dump(dict(final26=final26), open('/tmp/claude-1000/s/579090852145/scratchpad/final26.json', 'w'))
