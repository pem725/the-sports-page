#!/usr/bin/env python3
"""Receipt for queue/225-record-lies.html (records that outrun their points).

Reads only committed data:
  data/record-luck.json          MLB runs and records 1962-2025 (MLB Stats API) and NFL
                                 points 1999-2025 (nflverse), from fetch_record_luck.py
  data/nfl/nflverse-games.csv    the 2026 season so far
"Luck" is wins above what the scoring margin predicts (Pythagorean expectation:
exponent 2.37 for the NFL, 1.83 for MLB), scaled to a full season: 17 games or 162.
Prints one JSON object of every printed estimate.
"""
import csv
import json
import math
import pathlib
import statistics as S

REPO = pathlib.Path(__file__).resolve().parents[2]
D = json.loads((REPO / "data/record-luck.json").read_text())
FR = {"OAK": "LV", "SD": "LAC", "STL": "LA"}          # relocations: one franchise, one key
MLB_SKIP = {1972, 1981, 1994, 1995, 2020}             # strike-shortened or 60-game seasons
LUCKY = 1.5                                           # NFL: 1.5 wins a season either way


def pyth(f, a, k):
    return f ** k / (f ** k + a ** k)


def corr(a, b):
    ma, mb, sa, sb = S.mean(a), S.mean(b), S.pstdev(a), S.pstdev(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / len(a) / sa / sb


def fisher(r, n):
    z, se = math.atanh(r), 1 / math.sqrt(n - 3)
    return math.tanh(z - 1.96 * se), math.tanh(z + 1.96 * se)


# --- NFL history ---------------------------------------------------------------
nfl = {}
for r in D["nfl"]:
    g = r["w"] + r["l"] + r["t"]
    wp = (r["w"] + .5 * r["t"]) / g
    nfl[(r["season"], FR.get(r["team"], r["team"]))] = (wp - pyth(r["pf"], r["pa"], 2.37)) * 17
pairs = [(l, nfl[(y + 1, t)]) for (y, t), l in nfl.items() if (y + 1, t) in nfl]
r_nfl = corr(*zip(*pairs))
lo, hi = fisher(r_nfl, len(pairs))
grp = {"lucky": [p for p in pairs if p[0] >= LUCKY],
       "middle": [p for p in pairs if -LUCKY < p[0] < LUCKY],
       "unlucky": [p for p in pairs if p[0] <= -LUCKY]}
two = [(y, t) for (y, t), l in nfl.items()
       if l >= LUCKY and nfl.get((y + 1, t), -9) >= LUCKY and (y + 2, t) in nfl]
third = [nfl[(y + 2, t)] for y, t in two]

# --- MLB history ---------------------------------------------------------------
mlb = {}
for r in D["mlb"]:
    if r["season"] in MLB_SKIP:
        continue
    g = r["w"] + r["l"]
    mlb[(r["season"], r["id"])] = (r["w"] / g - pyth(r["rs"], r["ra"], 1.83)) * 162
mp = [(l, mlb[(y + 1, t)]) for (y, t), l in mlb.items() if (y + 1, t) in mlb]
r_mlb = corr(*zip(*mp))
mbig = [p for p in mp if p[0] >= 5]

# --- 2026 so far ---------------------------------------------------------------
agg = {}
with open(REPO / "data/nfl/nflverse-games.csv") as f:
    for gm in csv.DictReader(f):
        if gm["season"] != "2026" or gm["game_type"] != "REG" or not gm["home_score"]:
            continue
        hs, as_ = int(gm["home_score"]), int(gm["away_score"])
        for t, pf, pa in ((gm["home_team"], hs, as_), (gm["away_team"], as_, hs)):
            a = agg.setdefault(t, dict(w=0, l=0, t=0, pf=0, pa=0))
            a["w" if pf > pa else "l" if pf < pa else "t"] += 1
            a["pf"] += pf
            a["pa"] += pa
now = {}
for t, a in agg.items():
    g = a["w"] + a["l"] + a["t"]
    ew = pyth(a["pf"], a["pa"], 2.37) * g
    now[t] = dict(a, g=g, ew=ew, gap=a["w"] + .5 * a["t"] - ew)

out = dict(nfl_pairs=len(pairs), nfl_r=r_nfl, nfl_r_lo=lo, nfl_r_hi=hi,
           mlb_pairs=len(mp), mlb_r=r_mlb, nfl_seasons=len(nfl))
for k, ps in grp.items():
    out[f"{k}_n"] = len(ps)
    out[f"{k}_now"] = S.mean(p[0] for p in ps)
    out[f"{k}_next"] = S.mean(p[1] for p in ps)
out.update(two_n=len(two), third_lucky=sum(x >= LUCKY for x in third),
           third_mean=S.mean(third),
           base_lucky_per100=100 * sum(l >= LUCKY for l in nfl.values()) / len(nfl),
           mlb5_n=len(mbig), mlb5_now=S.mean(p[0] for p in mbig),
           mlb5_next=S.mean(p[1] for p in mbig), mlb5_again=sum(p[1] >= 0 for p in mbig))
for t in ("SF", "CHI", "DEN", "BUF", "KC", "LAC", "TB", "HOU"):
    n = now[t]
    out[f"{t}_ew"] = n["ew"]
    out[f"{t}_el"] = n["g"] - n["ew"]
    out[f"{t}_gap"] = n["gap"]
    out[f"{t}_pf"] = n["pf"]
    out[f"{t}_pa"] = n["pa"]
for t in ("SF", "CHI", "DEN", "BUF", "KC", "LAC", "TB", "HOU"):
    out[f"{t}_2025"] = nfl[(2025, t)]
for k, ps in grp.items():                      # 95% range for the next-year average
    nx = [p[1] for p in ps]
    h = 1.96 * S.stdev(nx) / math.sqrt(len(nx))
    out[f"{k}_next_lo"], out[f"{k}_next_hi"] = S.mean(nx) - h, S.mean(nx) + h
out["KC_2025_ew"] = pyth(362, 328, 2.37) * 17
print(json.dumps(out))
