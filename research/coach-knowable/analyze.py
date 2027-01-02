#!/usr/bin/env python3
"""How many games until we know what kind of NFL head coach we have?

    python3 research/coach-knowable/analyze.py      # writes results.json

The editor's question (2027-01-02): a survival-style curve of how far a coach's running
record sits from his career average, for coaches with enough games to call it a career
(100+). Data: nflverse games (~/.cache, never committed), regular season 1999-2025.
Sample: coaches whose first head-coaching game is 2000 or later (no early games missing)
and who have 100+ games, across every team they coached.

Two views, because the first one flatters itself:
  CONVERGENCE  |running win share after n games - career win share|. The career figure
               contains the first n games, so the gap must shrink to zero at the end.
  FORECAST     win share in games 1..n against win share in every game AFTER n (the games
               it has not seen): correlation, and the typical miss in wins per 17 games.
               This is the honest answer to "when do we know?"
Chance baseline for the forecast: a coin-flip coach's first n games predict nothing.
"""
import csv, json, pathlib
from collections import defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
G = pathlib.Path.home() / ".cache/sports-page/nflverse/games.csv"
rng = np.random.default_rng(20270102)
rows = sorted([r for r in csv.DictReader(open(G)) if r["game_type"] == "REG" and r["home_score"] not in ("", "NA")
               and 1999 <= int(r["season"]) <= 2025], key=lambda r: (r["gameday"], r["game_id"]))
games = defaultdict(list)
first = {}
for r in rows:
    hs, as_ = float(r["home_score"]), float(r["away_score"])
    for coach, pf, pa in ((r["home_coach"], hs, as_), (r["away_coach"], as_, hs)):
        games[coach].append(1.0 if pf > pa else 0.5 if pf == pa else 0.0)
        first.setdefault(coach, int(r["season"]))
# head coaches whose careers began before 1999 (their early games are missing here)
PRE1999 = {"Bill Belichick", "Bill Parcells", "Marty Schottenheimer", "Dennis Green", "Art Shell", "Dick Vermeil",
           "Mike Holmgren", "Dan Reeves", "Tom Coughlin", "Norv Turner", "Jim Fassel", "Mike Shanahan", "Tony Dungy",
           "Jeff Fisher", "Andy Reid", "Bill Cowher", "Dave Wannstedt", "Brian Billick", "Dom Capers", "Mike Riley",
           "Steve Mariucci", "Chris Palmer", "Bruce Coslet", "Wade Phillips", "Joe Gibbs", "Jon Gruden", "Pete Carroll"}
import os
MIN = int(os.environ.get("CK_MIN", 100))
coaches = {c: np.array(g) for c, g in games.items() if first[c] >= 2000 and c not in PRE1999 and len(g) >= MIN}
res = {"n_coaches": len(coaches), "min_games": MIN, "excluded_pre1999": sorted(PRE1999), "seasons": [1999, 2025],
       "median_career_games": float(np.median([len(g) for g in coaches.values()]))}
N = [n for n in (8, 17, 34, 51, 68, 85, 100) if n < MIN] + [MIN]
conv = {}
for n in range(1, MIN + 1):
    gaps = [abs(g[:n].mean() - g.mean()) for g in coaches.values()]
    conv[n] = (float(np.median(gaps)), float(np.percentile(gaps, 90)), float(np.mean([x <= 1 / 17 for x in gaps])))
res["convergence"] = {str(n): [round(v, 4) for v in conv[n]] for n in N}
# games until half / 90% of coaches sit within one win a season (1/17) of their career rate, and stay there
def settle(share):
    for n in range(1, MIN + 1):
        if conv[n][2] >= share and all(conv[m][2] >= share for m in range(n, MIN + 1)): return n
res["settle_half"] = settle(0.5); res["settle_90"] = settle(0.9)
fore = {}
for n in N[:-1]:
    a = np.array([g[:n].mean() for g in coaches.values()]); b = np.array([g[n:].mean() for g in coaches.values()])
    r = np.corrcoef(a, b)[0, 1]
    bs = []
    idx = np.arange(len(a))
    for _ in range(2000):
        i = rng.choice(idx, len(idx)); bs.append(np.corrcoef(a[i], b[i])[0, 1])
    # forecast later record from early record (shrunk by the fitted slope); typical miss in wins per 17
    slope, icpt = np.polyfit(a, b, 1)
    miss = np.abs(b - (icpt + slope * a)).mean() * 17
    naive = np.abs(b - a).mean() * 17          # assume he is exactly his early record
    flat = np.abs(b - b.mean()).mean() * 17    # know nothing: everyone is average
    fore[str(n)] = dict(r=round(float(r), 3), lo=round(float(np.percentile(bs, 2.5)), 3), hi=round(float(np.percentile(bs, 97.5)), 3),
                        slope=round(float(slope), 3), miss_w=round(float(miss), 2), naive_w=round(float(naive), 2), flat_w=round(float(flat), 2))
res["forecast"] = fore
res["career_spread_w"] = round(float(np.std([g.mean() for g in coaches.values()]) * 17), 2)
(HERE / os.environ.get("CK_OUT", "results.json")).write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res, indent=1))
print(sorted(((c, len(g), round(g.mean(), 3)) for c, g in coaches.items()), key=lambda x: -x[2]))
