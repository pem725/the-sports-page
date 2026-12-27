"""Which parts of a football game move the score, and which does a team own?

Two numbers per factor, from data.csv (0_extract.py):

  MOVES  - share of single-game margin it explains (r^2, factor alone).
  OWNS   - split-half reliability inside a season: a team's average in odd
           weeks against its average in even weeks (r). Weather has r near 0;
           a trait has r well above it.
  CARRY  - the test that combines them: the factor's odd-week average against
           the team's EVEN-week point margin (r), and the reverse, averaged.
           This is "does it win the games you have not played yet".

Bootstrap 95% ranges resample team-seasons. Prints one JSON object.
"""
import csv, json, os, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
F = ["to_net", "pen_net", "sack_net", "expl_net", "succ_net", "third_net"]
rows = list(csv.DictReader(open(os.path.join(HERE, "data.csv"))))
for r in rows:
    for k in F + ["margin"]: r[k] = float(r[k])

# single-game MOVES
y = np.array([r["margin"] for r in rows])
moves = {k: float(np.corrcoef([r[k] for r in rows], y)[0, 1] ** 2) for k in F}
X = np.column_stack([[r[k] for r in rows] for k in F] + [np.ones(len(rows))])
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
joint_r2 = float(1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum())
pts_per = {k: float(b) for k, b in zip(F, beta)}

# team-season halves
ts = {}
for r in rows:
    key = (r["season"], r["team"]); half = int(r["week"]) % 2
    ts.setdefault(key, [[], []])[half].append(r)
keys = [k for k, (a, b) in ts.items() if len(a) >= 6 and len(b) >= 6]
def means(half, k): return np.array([np.mean([g[k] for g in ts[t][half]]) for t in keys])
H = {k: (means(0, k), means(1, k)) for k in F + ["margin"]}

def stats(idx):
    out = {}
    for k in F:
        a0, a1 = H[k][0][idx], H[k][1][idx]
        m0, m1 = H["margin"][0][idx], H["margin"][1][idx]
        owns = np.corrcoef(a0, a1)[0, 1]
        carry = (np.corrcoef(a0, m1)[0, 1] + np.corrcoef(a1, m0)[0, 1]) / 2
        out[k] = (owns, carry)
    m0, m1 = H["margin"][0][idx], H["margin"][1][idx]
    out["margin"] = (np.corrcoef(m0, m1)[0, 1], None)
    return out

n = len(keys); base = stats(np.arange(n))
random.seed(1225); boots = []
for _ in range(2000):
    boots.append(stats(np.array([random.randrange(n) for _ in range(n)])))
def ci(k, j):
    v = sorted(b[k][j] for b in boots); return [float(v[49]), float(v[1949])]

res = {"team_games": len(rows), "team_seasons": n, "seasons": "2015-2025",
       "joint_r2": joint_r2}
for k in F:
    res[k] = {"moves_r2": moves[k], "pts_per_unit": pts_per[k],
              "owns_r": float(base[k][0]), "owns_ci": ci(k, 0),
              "carry_r": float(base[k][1]), "carry_ci": ci(k, 1)}
res["margin"] = {"owns_r": float(base["margin"][0]), "owns_ci": ci("margin", 0)}
print(json.dumps(res, indent=1))
