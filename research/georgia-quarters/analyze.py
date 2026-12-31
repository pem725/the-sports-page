#!/usr/bin/env python3
"""Do Kirby Smart's Georgia teams start fast? Every season 2016-2026, by quarter.

    python3 research/georgia-quarters/analyze.py --extract   # needs the CFBD cache
    python3 research/georgia-quarters/analyze.py             # from committed games.json

THE CLAIM (ESPN, 2026-12-30): Smart's pregame speeches get Georgia ready to play,
shown by its first quarters (FBS-best 156 scored, 20 allowed in 2026).
THE TEST: the speeches are a constant of his tenure, so if they drive fast starts,
fast starts should show up every season, not just this one. For each season:
Georgia's margin per game in each quarter, games against major-college (FBS)
teams only, regulation quarters only. Ranges: bootstrap over games (2,000 draws).
Base rate: among all strong FBS team-seasons (scoring margin 14+ a game), how often
is the first quarter the best quarter? The fourth quarter is often starters
resting, so we also compare the first quarter with the second alone.

--extract writes games.json: every FBS-vs-FBS game's quarter scores, 2016-2026,
from CFBD /games (~/.cache/sports-page/cfbd/, never committed). Scores are facts;
the compact file is committed so the receipt needs no API.
"""
import json, pathlib, sys
from collections import defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
CACHE = pathlib.Path.home() / ".cache/sports-page/cfbd/games_year-{}_seasonType-both.json"
YEARS = range(2016, 2027)
CUTOFF = "2026-12-06"   # through the SEC title game; the playoff is not in this file


def extract():
    out = []
    for y in YEARS:
        for x in json.load(open(str(CACHE).format(y))):
            if not x.get("completed") or x.get("homeClassification") != "fbs" or x.get("awayClassification") != "fbs":
                continue
            if x["startDate"][:10] > CUTOFF and y == 2026:
                continue
            hl, al = x.get("homeLineScores"), x.get("awayLineScores")
            if not hl or not al or len(hl) < 4 or len(al) < 4:
                continue
            out.append([y, x["startDate"][:10], x["homeTeam"], x["awayTeam"], hl[:4], al[:4], x["homePoints"], x["awayPoints"]])
    (HERE / "games.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(len(out), "games")


def main():
    G = json.load(open(HERE / "games.json"))
    tq = defaultdict(list)    # (y, team) -> list of 4-quarter margins
    for y, d, h, a, hl, al, hp, ap in G:
        tq[(y, h)].append(np.array(hl) - np.array(al)); tq[(y, a)].append(np.array(al) - np.array(hl))
    rng = np.random.default_rng(20261231)
    res = {"seasons": {}, "first": YEARS[0], "last": YEARS[-1], "through": CUTOFF}
    best_q1 = 0
    for y in YEARS:
        m = np.array(tq[(y, "Georgia")]); n = len(m)
        q = m.mean(axis=0); others = m[:, 1:].mean(axis=1)
        bs = np.array([[m[i, 0].mean(), others[i].mean(), m[i, 1].mean()] for i in (rng.integers(0, n, n) for _ in range(2000))])
        lo, hi = np.percentile(bs, 2.5, axis=0), np.percentile(bs, 97.5, axis=0)
        teams = [k for k in tq if k[0] == y and len(tq[k]) >= 8]
        q1_rank = 1 + sum(1 for k in teams if np.mean([g[0] for g in tq[k]]) > q[0])
        best = int(np.argmax(q)) + 1; best_q1 += best == 1
        res["seasons"][str(y)] = dict(games=n, q=[round(float(v), 2) for v in q], best_quarter=best,
                                      q1=round(float(q[0]), 2), q1_lo=round(float(lo[0]), 2), q1_hi=round(float(hi[0]), 2),
                                      rest=round(float(others.mean()), 2), rest_lo=round(float(lo[1]), 2), rest_hi=round(float(hi[1]), 2),
                                      q2=round(float(q[1]), 2), q1_rank=q1_rank, n_teams=len(teams))
    res["seasons_q1_best"] = best_q1
    res["n_seasons"] = len(YEARS)
    # base rate among strong teams
    strong = [k for k, v in tq.items() if len(v) >= 8 and np.mean([g.sum() for g in v]) >= 14]
    qbest = [int(np.argmax(np.mean(tq[k], axis=0))) + 1 for k in strong]
    q1_gt_q2 = [np.mean(tq[k], axis=0)[0] > np.mean(tq[k], axis=0)[1] for k in strong]
    res["strong"] = dict(n=len(strong), q1_best=qbest.count(1), q2_best=qbest.count(2), q3_best=qbest.count(3), q4_best=qbest.count(4),
                         q1_beats_q2=int(sum(q1_gt_q2)))
    # Georgia: seasons where first quarter beat second
    res["ga_q1_beats_q2"] = sum(1 for v in res["seasons"].values() if v["q1"] > v["q2"])
    # Auburn 2026
    for y, d, h, a, hl, al, hp, ap in G:
        if y == 2026 and "Auburn" in (h, a) and "Georgia" in (h, a):
            ga = hl if h == "Georgia" else al; au = al if h == "Georgia" else hl
            res["auburn"] = dict(date=d, ga=ga, au=au, ga_pts=sum(ga), au_pts=sum(au))
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    for y, v in res["seasons"].items():
        print(y, v["games"], "Q", v["q"], "best", v["best_quarter"], "q1 %.1f (%.1f,%.1f) rest %.1f (%.1f,%.1f) q1rank %d/%d" % (
            v["q1"], v["q1_lo"], v["q1_hi"], v["rest"], v["rest_lo"], v["rest_hi"], v["q1_rank"], v["n_teams"]))
    print({k: res[k] for k in ("seasons_q1_best", "strong", "ga_q1_beats_q2", "auburn")})


if __name__ == "__main__":
    if "--extract" in sys.argv:
        extract()
    main()
