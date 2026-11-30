#!/usr/bin/env python3
"""Receipt for "90 of 92 Backs Were Worse in the Pros" (queue/215-henderson.html).

Recomputes every estimate the piece prints, from files committed under
research/constructs/football/data/ (built by 4_build_rb.py and 18_run_yards.py;
the R in 5_rb_same_player.R and 12_rb_sustain.R is the original analysis, and
this is its Python twin). Prints one JSON object; see scripts/check_receipts.py.
"""
import csv
import json
import pathlib

import numpy as np

D = pathlib.Path(__file__).resolve().parents[2] / "research" / "constructs" / "football" / "data"


def rows(name):
    with open(D / name, newline="") as f:
        return list(csv.DictReader(f))


def boot(x, f, B=4000, seed=3):
    rng = np.random.default_rng(seed)
    n = len(x[0])
    v = [f(*(a[i] for a in x)) for i in (rng.integers(0, n, n) for _ in range(B))]
    return np.quantile(v, [0.025, 0.975])


out = {}

# --- the same back in both leagues: 200+ carries in each
link = [r for r in rows("rb_link.csv") if float(r["cfb_car"]) >= 200 and float(r["nfl_car"]) >= 200]
c = np.array([float(r["cfb_ypc"]) for r in link]); n = np.array([float(r["nfl_ypc"]) for r in link])
out["backs"] = len(link)
out["backs_lower"] = int((n < c).sum())
out["cfb_ypc"] = c.mean(); out["cfb_ypc_lo"], out["cfb_ypc_hi"] = boot([c], np.mean)
out["nfl_ypc"] = n.mean(); out["nfl_ypc_lo"], out["nfl_ypc_hi"] = boot([n], np.mean)
d = c - n
out["drop"] = d.mean(); out["drop_lo"], out["drop_hi"] = boot([d], np.mean)
out["r"] = np.corrcoef(c, n)[0, 1]; out["r_lo"], out["r_hi"] = boot([c, n], lambda a, b: np.corrcoef(a, b)[0, 1])
out["slope"] = np.polyfit(c, n, 1)[0]                     # NFL yards gained per extra college yard
hend = [r for r in link if r["name"] == "Darrell Henderson"]
out["henderson_nfl_ypc"] = float(hend[0]["nfl_ypc"]) if hend else None

# --- the league and the selection: all backs with 100+ carries in a season, 2014-2025
cfb = [r for r in rows("rb_cfb.csv") if float(r["car"]) >= 100]
nfl = [r for r in rows("rb_nfl.csv") if float(r["car"]) >= 100 and int(r["year"]) <= 2025]
out["league_cfb_ypc"] = sum(float(r["yds"]) for r in cfb) / sum(float(r["car"]) for r in cfb)
out["league_nfl_ypc"] = sum(float(r["yds"]) for r in nfl) / sum(float(r["car"]) for r in nfl)
season_ypc = np.array([float(r["yds"]) / float(r["car"]) for r in cfb])
out["college_percentile"] = float(np.median([(season_ypc < v).mean() * 100 for v in c]))

# --- chance: one run, then a season of them
ry = rows("run_yards.csv")
y = np.repeat([int(r["yards"]) for r in ry], [int(r["runs"]) for r in ry])
out["runs"] = len(y); out["run_mean"] = y.mean(); out["run_median"] = float(np.median(y))
sd = y.std(ddof=1); out["run_sd"] = sd
# Every NFL back-season with 100+ carries, 1999-2025 (rb_hist.csv, nflverse): the
# widest sample we hold. The run spread comes from 2018-2025 play-by-play.
hist = [r for r in rows("rb_hist.csv") if float(r["car"]) >= 100 and int(r["year"]) <= 2025]
car = np.array([float(r["car"]) for r in hist]); ypc = np.array([float(r["yds"]) / float(r["car"]) for r in hist])
chance_var = np.mean(sd ** 2 / car)                       # the spread luck alone would make
true_var = ypc.var(ddof=1) - chance_var                   # what is left is the backs (and their lines)
out["back_seasons"] = len(hist)
out["chance_share_pct"] = 100 * chance_var / ypc.var(ddof=1)
out["n_half"] = sd ** 2 / true_var                        # reliability 0.5
out["n_80"] = 4 * sd ** 2 / true_var                      # reliability 0.8: r/(1-r) = 4

print(json.dumps({k: (round(float(v), 4) if v is not None else None) for k, v in out.items()}))
