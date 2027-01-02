"""Forecast the 2026-27 CFP semifinals and title from the seven-variable model (no lines).
Same model as quarterfinals.py (trained on every 2025 and 2026 regular-season game with four
prior games); team profiles now run through the quarterfinals. The Georgia semifinal is
forecast against both possible opponents until Texas-Wake Forest is played (Jan 2, 2027).
Title chances: each game is normal(margin, sigma), neutral site; exact over the bracket.
    python3 research/cfp-forecast/semifinals.py          # writes semifinals.json"""
import json, sys, math
import numpy as np
sys.path.insert(0, 'research/cfp-forecast')
from model import season_rows, Ridge, X, FEATS
r25, _ = season_rows(2025); r26, prof = season_rows(2026)
train = [r for r in r25 + r26 if not r['post']]
y = np.array([r['y'] for r in train])
full = Ridge().fit(X(train, FEATS), y)

def one_way(a, b):
    row = dict(x={k: prof[a][k] - prof[b][k] for k in FEATS}, home=0, y=0)
    Xm = X([row], FEATS)
    return float(full.prob(Xm)[0]), float(full.pred(Xm)[0])

def game(a, b):
    # neutral site: average both orderings so P(a over b) + P(b over a) = 1
    # (the fitted intercept would otherwise favor whichever team is listed first)
    pa, ma = one_way(a, b); pb, mb = one_way(b, a)
    return (pa + 1 - pb) / 2, (ma - mb) / 2

phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
semi1 = ('Notre Dame', 'Utah')
others = ['Texas', 'Wake Forest']
out = dict(n_train=len(train), sigma=full.sig, semis={}, title={}, intercept_check=one_way('Notre Dame', 'Utah')[0] + one_way('Utah', 'Notre Dame')[0])
p, m = game(*semi1); out['semis']['Notre Dame-Utah'] = dict(p=p, margin=m)
for o in others:
    p, m = game('Georgia', o); out['semis'][f'Georgia-{o}'] = dict(p=p, margin=m)
# title chances, given the Texas-Wake Forest winner
for o in others:
    teams = ['Notre Dame', 'Utah', 'Georgia', o]
    ps = {}
    pA = game('Notre Dame', 'Utah')[0]; pB = game('Georgia', o)[0]
    reach = {'Notre Dame': pA, 'Utah': 1 - pA, 'Georgia': pB, o: 1 - pB}
    for t in teams:
        foes = ['Georgia', o] if t in ('Notre Dame', 'Utah') else ['Notre Dame', 'Utah']
        ps[t] = reach[t] * sum(reach[f] * game(t, f)[0] for f in foes)
    out['title'][o] = ps
    print(f'If {o}:', {t: round(100 * v) for t, v in ps.items()}, 'sum', round(sum(ps.values()), 3))
for k, v in out['semis'].items():
    print(k, round(100 * v['p']), 'in 100, by', round(v['margin'], 1))
out['profiles'] = {t: prof[t] for t in ['Notre Dame', 'Utah', 'Georgia'] + others}
json.dump(out, open('research/cfp-forecast/semifinals.json', 'w'), indent=1)
