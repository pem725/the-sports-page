#!/usr/bin/env python3
"""Do college teams that win more than their scoring says keep doing it?

    python3 research/close-wins/analyze.py        # writes results.json

THE DESIGN. Every FBS team-season 2006-2025 with at least 11 games. Split each
into its first 8 games and everything after (bowls included). For the first 8:
  expected wins = 8 x PF^2.5 / (PF^2.5 + PA^2.5), the Pythagorean exponent this
  repo measured for college (data/cfbpoints/findings.md: 2.5);
  luck = actual wins - expected wins.
A "lucky" team beat its scoring by 1.5 wins or more over those 8 games. We ask
what it did afterwards: its win rate in the later games, against its first-8 win
rate and against what its first-8 scoring said it should win. Plus one-score
games (decided by 8 or fewer): does a good record in them carry over?

Data: data/cfb-team-games.csv (season, team, week, pf, pa; regular season) and
data/cfb-postseason-games.json (bowls and playoff), FBS teams per
data/cfbpoints/team_seasons.json. All committed; no API calls.
Kentucky 2026 comes from data/ypp-cfb-games.json plus its Music City Bowl
(Penn State 27, Kentucky 20, 2026-12-30), the same way.
"""
import csv, json, os, pathlib
from collections import defaultdict
import numpy as np

R = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
EXP = 2.5
FIRST = int(os.environ.get("CW_FIRST", 8))       # sensitivity.py varies these
LUCKY = float(os.environ.get("CW_LUCKY", 1.5))
OUT = os.environ.get("CW_OUT", "results.json")

fbs = {(t["season"], t["team"]) for t in json.load(open(R / "data/cfbpoints/team_seasons.json"))["CFB"]}
games = defaultdict(list)                    # (season, team) -> [(order, pf, pa)]
for r in csv.DictReader(open(R / "data/cfb-team-games.csv")):
    k = (int(r["season"]), r["team"])
    if k in fbs:
        games[k].append((int(r["week"]), int(r["pf"]), int(r["pa"])))
for g in json.load(open(R / "data/cfb-postseason-games.json")):
    for me, op, pf, pa in ((g["home"], g["away"], g["hp"], g["ap"]), (g["away"], g["home"], g["ap"], g["hp"])):
        k = (g["season"], me)
        if k in fbs:
            games[k].append((99, pf, pa))


def pyth(pf, pa):
    return pf ** EXP / (pf ** EXP + pa ** EXP) if pf + pa else .5


def split(gs):
    gs = sorted(gs)
    a, b = gs[:FIRST], gs[FIRST:]
    wins = lambda x: sum((pf > pa) + .5 * (pf == pa) for _, pf, pa in x)
    pfa, paa = sum(x[1] for x in a), sum(x[2] for x in a)
    one = lambda x: [(pf > pa) for _, pf, pa in x if abs(pf - pa) <= 8 and pf != pa]
    return dict(w1=wins(a), x1=FIRST * pyth(pfa, paa), n2=len(b), w2=wins(b),
                x2=len(b) * pyth(pfa, paa), close1=one(a), close2=one(b))


rows = [split(g) for k, g in games.items() if len(g) >= 11 and k[0] >= 2006]
for r in rows:
    r["luck"] = r["w1"] - r["x1"]
rng = np.random.default_rng(20261231)


def group(sel):
    s = [r for r in rows if sel(r)]
    w1 = sum(r["w1"] for r in s) / (FIRST * len(s))
    w2 = sum(r["w2"] for r in s) / sum(r["n2"] for r in s)
    x2 = sum(r["x2"] for r in s) / sum(r["n2"] for r in s)
    bs, bf = [], []
    for _ in range(2000):
        i = rng.integers(0, len(s), len(s)); t = [s[j] for j in i]
        bs.append(sum(r["w2"] for r in t) / sum(r["n2"] for r in t))
        bf.append(sum(r["w1"] for r in t) / (FIRST * len(t)))
    return dict(n=len(s), first_per100=round(100 * w1, 1),
                first_lo=round(100 * float(np.percentile(bf, 2.5)), 1), first_hi=round(100 * float(np.percentile(bf, 97.5)), 1), later_per100=round(100 * w2, 1),
                later_lo=round(100 * float(np.percentile(bs, 2.5)), 1), later_hi=round(100 * float(np.percentile(bs, 97.5)), 1),
                scoring_said_per100=round(100 * x2, 1),
                luck_first=round(float(np.mean([r["luck"] for r in s])), 2))


res = dict(n_team_seasons=len(rows), first_season=2006, last_season=2025,
           lucky=group(lambda r: r["luck"] >= LUCKY), unlucky=group(lambda r: r["luck"] <= -LUCKY),
           everyone=group(lambda r: True))
# luck repeat: correlation of first-8 luck with later luck (actual - expected, per game)
l1 = np.array([r["luck"] / FIRST for r in rows]); l2 = np.array([(r["w2"] - r["x2"]) / r["n2"] for r in rows])
res["luck_repeat_r"] = round(float(np.corrcoef(l1, l2)[0, 1]), 3)
# one-score games: teams that went 3-0 or better (no losses, 3+ wins) in close games over the first 8
c = [r for r in rows if len(r["close1"]) >= 3 and all(r["close1"]) and r["close2"]]
res["close_perfect"] = dict(n=len(c), later_close_wins=sum(sum(r["close2"]) for r in c),
                            later_close_games=sum(len(r["close2"]) for r in c))
res["close_perfect"]["later_per100"] = round(100 * res["close_perfect"]["later_close_wins"] / res["close_perfect"]["later_close_games"], 1)

# Kentucky 2026, same arithmetic
yg = json.load(open(R / "data/ypp-cfb-games.json"))
ky = []
for w, gl in yg["weeks"].items():
    for gid, (a, b) in gl:
        for me, op in ((a, b), (b, a)):
            if me[0] == 96:
                ky.append((int(w), me[5], op[5], op[1], me[4] / me[3] - op[4] / op[3]))
ky.sort()
ky_bowl = (99, 20, 27, "Penn State", None)
s = split([(w, pf, pa) for w, pf, pa, *_ in ky + [ky_bowl]])
res["kentucky"] = dict(w1=s["w1"], l1=FIRST - s["w1"], x1=round(s["x1"], 1), luck=round(s["w1"] - s["x1"], 1),
                       w2=s["w2"], l2=s["n2"] - s["w2"], x2=round(s["x2"], 1),
                       one_point_wins=sum(1 for _, pf, pa, *_ in ky[:FIRST] if pf - pa == 1),
                       ypp_first=round(float(np.mean([g[4] for g in ky[:FIRST]])), 1),
                       ypp_later=round(float(np.mean([g[4] for g in ky[FIRST:]])), 1),
                       games=[dict(week=g[0], opp=g[3], pf=g[1], pa=g[2]) for g in ky + [ky_bowl]])
(HERE / OUT).write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps({k: v for k, v in res.items() if k != "kentucky"}, indent=1))
print({k: v for k, v in res["kentucky"].items() if k != "games"})
