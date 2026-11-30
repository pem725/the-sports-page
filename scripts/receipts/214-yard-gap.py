#!/usr/bin/env python3
"""Receipt for "Same 4.4 Yards a Carry" (queue/214-yard-gap.html).

Recomputes from research/constructs/football/data/teams.csv (1_build_teams.py:
CFBD /stats/season and nflverse team stats). Team-season averages; intervals
from 4,000 resamples of team-seasons.

NOT HERE, on purpose: the college "sacks counted as passes" figure (5.0) and its
gap (0.8). They need college sack YARDS, which CFBD does not report; the piece
took them from ESPN and says they rest on one feed. Rebuilt from CFBD's sack
COUNT at the NFL's 6.6 yards a sack they come out 4.9 and 0.7, reported below as
cfb_as_passes_approx and gap_as_passes_approx for whoever edits the piece.
"""
import csv
import json
import pathlib

import numpy as np

T = pathlib.Path(__file__).resolve().parents[2] / "research" / "constructs" / "football" / "data" / "teams.csv"
R = list(csv.DictReader(open(T, newline="")))
f = lambda r, k: float(r[k])
cfb = [r for r in R if r["lg"] == "CFB"]; nfl = [r for r in R if r["lg"] == "NFL"]
c = np.array([f(r, "ypc") for r in cfb])                  # college, as it counts (sacks in)
nc = np.array([f(r, "ypc") for r in nfl])                 # NFL, the college way
nn = np.array([f(r, "ypc_nfl") for r in nfl])             # NFL, as it counts
rng = np.random.default_rng(4)


def gap_ci(a, b, B=4000):
    g = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(B)]
    return np.quantile(g, [0.025, 0.975])


out = {"cfb_team_seasons": len(cfb), "nfl_team_seasons": len(nfl),
       "cfb_ypc": c.mean(), "nfl_ypc_own": nn.mean(), "nfl_ypc_college_way": nc.mean()}
out["gap_as_runs"] = c.mean() - nc.mean(); out["gap_as_runs_lo"], out["gap_as_runs_hi"] = gap_ci(c, nc)
out["gap_as_counted"] = c.mean() - nn.mean(); out["gap_as_counted_lo"], out["gap_as_counted_hi"] = gap_ci(c, nn)
years = sorted({int(r["year"]) for r in R})
by = lambda rows, k, y: np.mean([f(r, k) for r in rows if int(r["year"]) == y])
out["seasons"] = len(years)
out["seasons_college_ahead"] = sum(by(cfb, "ypc", y) > by(nfl, "ypc", y) for y in years)
out["cfb_ypc_2024"] = by(cfb, "ypc", 2024); out["nfl_ypc_own_2024"] = by(nfl, "ypc_nfl", 2024)
sk = np.array([f(r, "sacks_allowed") for r in nfl]); sy = np.array([f(r, "sack_yds") for r in nfl])
out["nfl_yds_per_sack"] = -sy.sum() / sk.sum()
out["nfl_sacks_per_season"] = sk.mean()
ra = np.array([f(r, "rush_att") for r in cfb]); ry = np.array([f(r, "rush_yds") for r in cfb])
cs = np.array([f(r, "sacks_allowed") for r in cfb])
approx = (ry + out["nfl_yds_per_sack"] * cs) / (ra - cs)
out["cfb_as_passes_approx"] = approx.mean(); out["gap_as_passes_approx"] = approx.mean() - nn.mean()
ks = [r for r in cfb if r["team"] == "Kent State" and r["year"] == "2024"][0]
out["kent_state_2024_sacks"] = f(ks, "sacks_allowed")
print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
