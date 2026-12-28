"""Which regular-season measure picks playoff winners? 2002-2025, held out by season.

For every playoff game, each measure becomes one number: home team minus away team.
A one-measure logistic model (plus a home-field term, zero at neutral sites) is fit
on every OTHER season and asked to pick this season's games: leave-one-season-out,
so no game is ever graded by a model that saw it.

Also graded, with no fitting at all:
  home      the home team (the higher seed, except at the Super Bowl)
  record    the team with more wins (home team on a tie)
  crowd     the closing point spread's favorite (nflverse spread_line)

Ranges: 95% from 2,000 bootstrap resamples of whole seasons. Prints JSON.
Run 0_extract.py first (it writes teams.csv and playoffs.csv).
"""
import csv, json, os, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST, LAST = 2002, 2025
M = ["margin", "succ_net", "epa_net", "to_net", "close_wpct", "late_margin", "wins"]

T = {}
for r in csv.DictReader(open(os.path.join(HERE, "teams.csv"))):
    T[(int(r["season"]), r["team"])] = {k: (float(r[k]) if r[k] != "" else 0.5 if k == "close_wpct" else 0.0) for k in M}
G = [r for r in csv.DictReader(open(os.path.join(HERE, "playoffs.csv"))) if FIRST <= int(r["season"]) <= LAST]
for g in G:
    s = int(g["season"]); h, a = T[(s, g["home"])], T[(s, g["away"])]
    g["d"] = {k: h[k] - a[k] for k in M}
    g["s"] = s; g["y"] = int(g["home_won"]); g["hf"] = 0 if g["neutral"] == "1" else 1
    g["sp"] = float(g["spread_line"]) if g["spread_line"] not in ("", None) else 0.0

def fit(X, y, iters=30):
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + 1e-6 * np.eye(len(b))
        b += np.linalg.solve(H, X.T @ (y - p))
    return b

seasons = sorted({g["s"] for g in G})
pred = {k: {} for k in M}        # measure -> game index -> P(home wins)
for s in seasons:
    tr = [i for i, g in enumerate(G) if g["s"] != s]; te = [i for i, g in enumerate(G) if g["s"] == s]
    for k in M:
        X = np.array([[G[i]["hf"], G[i]["d"][k]] for i in tr]); y = np.array([G[i]["y"] for i in tr])
        b = fit(X, y)
        for i in te:
            pred[k][i] = float(1 / (1 + np.exp(-(b[0] * G[i]["hf"] + b[1] * G[i]["d"][k]))))
n = len(G)
right = {k: np.array([(pred[k][i] > .5) == G[i]["y"] for i in range(n)], float) for k in M}
brier = {k: np.array([(pred[k][i] - G[i]["y"]) ** 2 for i in range(n)]) for k in M}
right["home"] = np.array([G[i]["y"] == 1 for i in range(n)], float)
right["record"] = np.array([(G[i]["d"]["wins"] >= 0) == G[i]["y"] for i in range(n)], float)
has_sp = np.array([G[i]["spread_line"] not in ("", None) and G[i]["sp"] != 0 for i in range(n)])
right["crowd"] = np.array([(G[i]["sp"] > 0) == G[i]["y"] if has_sp[i] else 0.5 for i in range(n)], float)

by_season = {s: [i for i in range(n) if G[i]["s"] == s] for s in seasons}
random.seed(1231)
boot = {k: [] for k in right}; bootb = {k: [] for k in M}; diff = {k: [] for k in M}
for _ in range(2000):
    idx = [i for s in random.choices(seasons, k=len(seasons)) for i in by_season[s]]
    for k in right: boot[k].append(right[k][idx].mean())
    for k in M:
        bootb[k].append(brier[k][idx].mean())
        diff[k].append(right[k][idx].mean() - right["record"][idx].mean())
q = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
out = {"seasons": f"{FIRST}-{LAST}", "games": n, "crowd_games": int(has_sp.sum())}
for k in right:
    out[k] = {"right": int(right[k].sum()) if k != "crowd" else int(right[k][has_sp].sum()),
              "rate": float(right[k].mean()) if k != "crowd" else float(right[k][has_sp].mean()),
              "ci": q(boot[k])}
    if k in M:
        out[k]["brier"] = float(brier[k].mean()); out[k]["brier_ci"] = q(bootb[k])
        out[k]["vs_record"] = float(np.mean(diff[k])); out[k]["vs_record_ci"] = q(diff[k])
# two-measure models: does anything add to point margin?
PAIRS = [("margin", "late_margin"), ("margin", "close_wpct"), ("margin", "succ_net"), ("margin", "to_net")]
for pair in PAIRS:
    pp = {}
    for s_ in seasons:
        tr = [i for i, g in enumerate(G) if g["s"] != s_]; te = [i for i, g in enumerate(G) if g["s"] == s_]
        X = np.array([[G[i]["hf"]] + [G[i]["d"][k] for k in pair] for i in tr]); y = np.array([G[i]["y"] for i in tr])
        b = fit(X, y)
        for i in te:
            z = b[0] * G[i]["hf"] + sum(b[j + 1] * G[i]["d"][k] for j, k in enumerate(pair))
            pp[i] = 1 / (1 + np.exp(-z))
    r_ = np.array([(pp[i] > .5) == G[i]["y"] for i in range(n)], float)
    d_ = [r_[idx].mean() - right["margin"][idx].mean() for idx in
          ([i for s in random.choices(seasons, k=len(seasons)) for i in by_season[s]] for _ in range(2000))]
    out["+".join(pair)] = {"right": int(r_.sum()), "rate": float(r_.mean()),
                           "vs_margin": float(np.mean(d_)), "vs_margin_ci": q(d_)}
# the ceiling: if the crowd's chances were exactly right, how many would even it pick?
from math import erf, sqrt
cp = np.array([0.5 * (1 + erf(G[i]["sp"] / 13.5 / sqrt(2))) for i in range(n) if has_sp[i]])
cy = np.array([G[i]["y"] for i in range(n) if has_sp[i]])
out["ceiling"] = {"expected_right_rate": float(np.maximum(cp, 1 - cp).mean()),
                  "fav_chance_mean": float(np.maximum(cp, 1 - cp).mean()),
                  "share_games_fav_under_60": float((np.maximum(cp, 1 - cp) < .6).mean()),
                  "share_games_fav_over_75": float((np.maximum(cp, 1 - cp) > .75).mean()),
                  "fav_won_rate": float(((cp > .5) == cy)[cp != .5].mean())}
# correlation among measures across team-seasons, for the "they are the same thing" point
rows = [v for (s, t), v in T.items() if FIRST <= s <= LAST]
A = np.array([[r[k] for k in M] for r in rows])
C = np.corrcoef(A.T)
out["corr_with_margin"] = {k: float(C[0, j]) for j, k in enumerate(M)}
print(json.dumps(out, indent=1))
