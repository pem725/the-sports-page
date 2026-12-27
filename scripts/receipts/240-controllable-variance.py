#!/usr/bin/env python3
"""Receipt for queue/240-controllable-variance.html.

Reads research/controllable-variance/data.csv (built by 0_extract.py from the
nflverse play-by-play, regular seasons 2015-2025) and prints one JSON object.

  *_game     share of ONE game's point margin the factor explains (r^2, %).
  *_kept     teams in the top quarter vs the bottom quarter of a factor in their
             odd-week games: what % of that gap they still hold in their
             even-week games (and the reverse split, averaged).
  *_gap1/2   the same two groups' point-margin gap, first half and other half.
  95% ranges: bootstrap over team-seasons (2,000 draws, seed 1228).
"""
import csv, json, pathlib, random
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
rows = list(csv.DictReader(open(ROOT / "research/controllable-variance/data.csv")))
F = {"to": "to_net", "succ": "succ_net", "sack": "sack_net",
     "third": "third_net", "expl": "expl_net", "pen": "pen_net"}

y = np.array([float(r["margin"]) for r in rows])
X = {k: np.array([float(r[c]) for r in rows]) for k, c in F.items()}

ts = {}
for i, r in enumerate(rows):
    ts.setdefault((r["season"], r["team"]), [[], []])[int(r["week"]) % 2].append(i)
keys = [k for k, (a, b) in ts.items() if len(a) >= 6 and len(b) >= 6]
def half(v, h): return np.array([v[ts[k][h]].mean() for k in keys])
H = {k: (half(v, 0), half(v, 1)) for k, v in X.items()}
M = (half(y, 0), half(y, 1))

def kept(k, idx):
    out, g1, g2 = [], [], []
    for a, b, ma, mb in ((H[k][0], H[k][1], M[0], M[1]), (H[k][1], H[k][0], M[1], M[0])):
        a, b, ma, mb = a[idx], b[idx], ma[idx], mb[idx]
        top, bot = a >= np.quantile(a, .75), a <= np.quantile(a, .25)
        d1 = a[top].mean() - a[bot].mean()
        out.append(100 * (b[top].mean() - b[bot].mean()) / d1)
        g1.append(ma[top].mean() - ma[bot].mean()); g2.append(mb[top].mean() - mb[bot].mean())
    return np.mean(out), np.mean(g1), np.mean(g2)

def r2(k, gi): return 100 * np.corrcoef(X[k][gi], y[gi])[0, 1] ** 2

n = len(keys); all_idx = np.arange(n)
gi_all = np.arange(len(rows))
out = {"team_games": len(rows), "team_seasons": n}
random.seed(1228)
boots_t = [np.array([random.randrange(n) for _ in range(n)]) for _ in range(2000)]
# game-level bootstrap resamples whole team-seasons' games
games_of = [ts[k][0] + ts[k][1] for k in keys]
for k in F:
    kp, g1, g2 = kept(k, all_idx)
    out[f"{k}_game"] = r2(k, gi_all)
    out[f"{k}_kept"] = kp
    out[f"{k}_gap1"], out[f"{k}_gap2"] = g1, g2
    kb = sorted(kept(k, b)[0] for b in boots_t)
    rb = sorted(r2(k, np.concatenate([games_of[j] for j in b])) for b in boots_t[:500])
    out[f"{k}_kept_lo"], out[f"{k}_kept_hi"] = kb[49], kb[1949]
    out[f"{k}_game_lo"], out[f"{k}_game_hi"] = rb[12], rb[487]

# one turnover's worth in points, holding the other five fixed
A = np.column_stack([X[k] for k in F] + [np.ones(len(y))])
beta = np.linalg.lstsq(A, y, rcond=None)[0]
out["pts_per_turnover"] = float(beta[0])
# which half-season number predicts the OTHER half's point margin (r)
def carry(a): return (np.corrcoef(a[0], M[1])[0, 1] + np.corrcoef(a[1], M[0])[0, 1]) / 2
out["succ_carry_r"] = carry(H["succ"]); out["to_carry_r"] = carry(H["to"])
out["margin_carry_r"] = carry(M)
print(json.dumps({k: float(v) if not isinstance(v, int) else v for k, v in out.items()}))
