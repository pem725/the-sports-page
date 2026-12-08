#!/usr/bin/env python3
"""The plain ratings a fan builds from the standings, and how much each one predicts.

    python3 scripts/cfb_record_ratings.py            # calibrate on 2005-2025 bowls, print the ladder

From the regular season alone (data/cfb-regular-games.json), for every FBS team:
  wp    winning share (record)
  sos   schedule: the average scoring margin of the teams it played
  mov   scoring margin per game, raw
  srs   margin adjusted for schedule and site: least squares, margin = r_a - r_b + h*home
FCS opponents are one pooled team called "FCS", never scored as zero.

Each rating is then CALIBRATED on games it never saw: every FBS bowl and playoff game
2005-2025 (data/cfb-postseason-games.json). For each model, the bowl margin is regressed on
the rating gaps (no intercept: the order of the two teams is arbitrary), which gives the
points a rating gap is worth and the spread left over. That is what turns a rating into an
honest chance, the same job the walk-forward slope does for SP+ in cfp_paths.py.
"""
import json
import math
import pathlib
from collections import defaultdict

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
HOME = 2.5
LADDER = [  # name, features, label
    ("record", ["wp"], "Record only"),
    ("record_sos", ["wp", "sos"], "Record + schedule"),
    ("margin", ["mov"], "Scoring margin"),
    ("srs", ["srs"], "Margin + schedule (SRS)"),
]


def _games(kind):
    return json.loads((REPO / f"data/cfb-{kind}-games.json").read_text())


def season_ratings(games):
    """games: one season's regular-season rows. Returns {team: {wp, sos, mov, srs, g}}."""
    G = []
    for g in games:
        a = g["home"] if g["hc"] == "fbs" else "FCS"
        b = g["away"] if g["ac"] == "fbs" else "FCS"
        if a == b:
            continue
        G.append((a, b, g["hp"] - g["ap"], 0 if g["neutral"] else 1))
    teams = sorted({t for a, b, *_ in G for t in (a, b)})
    ix = {t: i for i, t in enumerate(teams)}
    marg, wins, opp = defaultdict(list), defaultdict(list), defaultdict(list)
    for a, b, m, _ in G:
        marg[a].append(m); marg[b].append(-m)
        if m:
            wins[a].append(m > 0); wins[b].append(m < 0)
        opp[a].append(b); opp[b].append(a)
    mov = {t: float(np.mean(marg[t])) for t in teams}
    X = np.zeros((len(G), len(teams) + 1)); y = np.zeros(len(G))
    for k, (a, b, m, h) in enumerate(G):
        X[k, ix[a]], X[k, ix[b]], X[k, -1], y[k] = 1, -1, h, m
    pen = np.eye(len(teams) + 1) * 0.5; pen[-1, -1] = 0       # a little ridge, none on home field
    beta = np.linalg.solve(X.T @ X + pen, X.T @ y)
    srs = beta[:-1] - beta[:-1].mean()
    return {t: {"wp": float(np.mean(wins[t])) if wins[t] else 0.5, "mov": mov[t],
                "sos": float(np.mean([mov[o] for o in opp[t]])), "srs": float(srs[ix[t]]),
                "g": len(opp[t])} for t in teams if t != "FCS"}, float(beta[-1])


def all_seasons():
    by = defaultdict(list)
    for g in _games("regular"):
        by[g["season"]].append(g)
    return {y: season_ratings(gs)[0] for y, gs in by.items()}


def calibrate(R=None):
    """Fit each model on 2005-2025 bowls. Returns {model: {coef, sd, right, n, r2}}."""
    R = R or all_seasons()
    D = []
    for g in _games("postseason"):
        t = R.get(g["season"], {})
        if g["fbs"] and g["hp"] != g["ap"] and g["home"] in t and g["away"] in t and g["season"] <= 2025:
            D.append((t[g["home"]], t[g["away"]], g["hp"] - g["ap"] - (0 if g["neutral"] else HOME)))
    y = np.array([m for *_, m in D])
    out = {"n_games": len(D), "seasons": "2005-2025",
           "coin": {"coef": [], "sd": float(np.sqrt((y ** 2).mean())), "right": None, "n": len(D), "r2": 0.0}}
    for name, feats, _ in LADDER:
        X = np.array([[a[f] - b[f] for f in feats] for a, b, _ in D])
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ b
        out[name] = {"feats": feats, "coef": [float(v) for v in b], "sd": float(res.std()),
                     "right": int(((X @ b > 0) == (y > 0)).sum()), "n": len(D),
                     "r2": float(1 - (res ** 2).sum() / (y ** 2).sum())}
    return out


if __name__ == "__main__":
    C = calibrate()
    print(f"{C['n_games']} bowl and playoff games, {C['seasons']}")
    for name, feats, label in LADDER:
        c = C[name]
        print(f"  {label:26s} coef {np.round(c['coef'], 2)}  sd {c['sd']:.1f}  r2 {c['r2']:.3f}  "
              f"winners {c['right']}/{c['n']}")
    R26, h = season_ratings([g for g in _games("regular") if g["season"] == 2026])
    print("2026 home edge", round(h, 1))
    for t in ["Georgia", "Utah", "Notre Dame", "Wake Forest", "Texas", "Tennessee", "Miami", "BYU",
              "Indiana", "Texas Tech", "Iowa", "Boise State"]:
        print(" ", t, {k: round(v, 2) for k, v in R26[t].items()})
