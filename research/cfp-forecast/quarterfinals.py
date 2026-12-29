"""Forecast the four 2026-27 CFP quarterfinals from the seven-variable model (no lines).
Trained on every 2025 and 2026 regular-season game with four prior games; team profiles run
through the first round. Prints each game's chance and which variables move it."""
import json, sys, numpy as np
sys.path.insert(0, 'research/cfp-forecast')
from model import season_rows, Ridge, X, FEATS, LABEL
r25, _ = season_rows(2025); r26, prof = season_rows(2026)
train = [r for r in r25 + r26 if not r['post']]
y = np.array([r['y'] for r in train])
full = Ridge().fit(X(train, FEATS), y)
small = {name: Ridge().fit(X(train, fs), y) for name, fs in [('mov', ['mov']), ('ypp', ['ypp'])]}
QF = [('Miami', 'Utah'), ('Notre Dame', 'Iowa'), ('Georgia', 'BYU'), ('Texas', 'Wake Forest')]
out = {'n_train': len(train), 'sigma': full.sig, 'weights': dict(zip(FEATS + ['home'], map(float, full.b))), 'games': []}
for a, b in QF:
    row = dict(x={k: prof[a][k] - prof[b][k] for k in FEATS}, home=0, y=0)
    Xm = X([row], FEATS); p = float(full.prob(Xm)[0]); m = float(full.pred(Xm)[0])
    z = ((Xm - full.mu) / full.sd)[0]; contrib = {k: float(c) for k, c in zip(FEATS, z[:-1] * full.b[:-1])}
    alt = {n: float(mm.prob(X([row], [n]))[0]) for n, mm in small.items()}
    out['games'].append(dict(a=a, b=b, p=p, margin=m, contrib=contrib, alt=alt, prof_a=prof[a], prof_b=prof[b]))
    print(f'{a} over {b}: {100*p:.0f} in 100, by {m:+.1f}   (margin-only {100*alt["mov"]:.0f}, ypp-only {100*alt["ypp"]:.0f})')
    print('   ', ', '.join(f'{k} {v:+.1f}' for k, v in sorted(contrib.items(), key=lambda kv: -abs(kv[1]))))
print('train games', len(train), 'sigma', round(full.sig, 1), {k: round(v, 1) for k, v in out['weights'].items()})
json.dump(out, open('research/cfp-forecast/quarterfinals.json', 'w'), indent=1)
