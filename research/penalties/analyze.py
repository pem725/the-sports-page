#!/usr/bin/env python3
"""Penalties: a team habit that does not move the score?  NFL and college.

    python3 research/penalties/analyze.py        # writes results.json

1. SPLIT HALF (NFL 2006-2025; college FBS-vs-FBS 2025-2026). Each team-season's
   games split by alternating game. Of the most-penalized quarter in one half,
   how many are still in that quarter in the other half (chance 25)? And how did
   the most- and least-penalized quarters do on the scoreboard in the OTHER half?
2. NEW COACH (NFL). Penalties per game, one season to the next, for teams that
   kept their head coach and teams that changed. If the habit belongs to the
   coach, it should carry over less when the coach changes.

Data: nflverse play-by-play (~/.cache/sports-page/nflverse/pbp/, never committed;
a flagged play counts once, declined flags included, regular season only) and
CFBD /games/teams weekly files (~/.cache/sports-page/cfbd/gt/, never committed).
Only results.json is kept.
"""
import csv, glob, gzip, json, pathlib
from collections import Counter, defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PBP = pathlib.Path.home() / ".cache/sports-page/nflverse/pbp/play_by_play_{}.csv.gz"
GT = pathlib.Path.home() / ".cache/sports-page/cfbd/gt"
F = lambda v: float(v) if v not in ("", "NA") else 0.0
rng = np.random.default_rng(20261231)


def nfl_games():
    G = defaultdict(lambda: defaultdict(float)); info = {}; coach = defaultdict(Counter)
    for y in range(2006, 2026):
        with gzip.open(str(PBP).format(y), "rt") as f:
            for r in csv.DictReader(f):
                if r["season_type"] != "REG":
                    continue
                gid = r["game_id"]; h, a = r["home_team"], r["away_team"]
                if gid not in info:
                    info[gid] = (y, int(r["week"]), h, a, F(r["home_score"]), F(r["away_score"]))
                    coach[(y, h)][r["home_coach"]] += 1; coach[(y, a)][r["away_coach"]] += 1
                G[(y, h, gid)]; G[(y, a, gid)]
                if r["penalty"] == "1" and r["penalty_team"]:
                    G[(y, r["penalty_team"], gid)]["pen"] += 1
    seas = defaultdict(list)
    for (y, t, gid), g in G.items():
        _, wk, h, a, hs, as_ = info[gid]
        seas[(y, t)].append((wk, g["pen"], (hs - as_) if t == h else (as_ - hs)))
    return seas, {k: c.most_common(1)[0][0] for k, c in coach.items()}


def cfb_games():
    rows = defaultdict(list); cnt = Counter(); games = []
    for f in glob.glob(str(GT / "games_teams_*_w*.json")):
        y = int(f.split("_")[-2]); w = int(f.split("_w")[-1][:-5])
        for g in json.load(open(f)):
            if len(g["teams"]) == 2:
                games.append((y, w, g))
                for t in g["teams"]:
                    cnt[(y, t["team"])] += 1
    fbs = {k for k, v in cnt.items() if v >= 9}
    for y, w, g in games:
        a, b = g["teams"]
        if (y, a["team"]) not in fbs or (y, b["team"]) not in fbs:
            continue
        for me, op in ((a, b), (b, a)):
            s = {x["category"]: x["stat"] for x in me["stats"]}
            pen = float((s.get("totalPenaltiesYards", "0-0").split("-")[0]) or 0)
            rows[(y, me["team"])].append((w, pen, float(me["points"] or 0) - float(op["points"] or 0)))
    return {k: v for k, v in rows.items() if len(v) >= 8}


def split_half(seas):
    A, B = [], []
    for k, lst in seas.items():
        lst = sorted(lst)
        for half, out in ((lst[0::2], A), (lst[1::2], B)):
            out.append((np.mean([x[1] for x in half]), np.mean([x[2] for x in half])))
    a = np.array(A); b = np.array(B); n = len(a)

    # Per-game flag counts tie often (college especially), so "top quarter" depends on how
    # ties are broken. Point estimates average over TIES random tie-breaks; each bootstrap
    # draw takes a fresh tie-break, so the 95% range carries that noise too.
    TIES = 200

    def stats(i):
        ja, jb = rng.uniform(0, 1e-6, len(i)), rng.uniform(0, 1e-6, len(i))
        pa, pb = a[i, 0] + ja, b[i, 0] + jb
        stay = tops = 0; tm, bm = [], []
        for x, y, ym in ((pa, pb, b[i, 1]), (pb, pa, a[i, 1])):
            t = x >= np.quantile(x, .75); u = x <= np.quantile(x, .25)
            stay += int((y[t] >= np.quantile(y, .75)).sum()); tops += int(t.sum())
            tm += list(ym[t]); bm += list(ym[u])
        rep = np.corrcoef(a[i, 0], b[i, 0])[0, 1]
        pred = (np.corrcoef(a[i, 0], b[i, 1])[0, 1] + np.corrcoef(b[i, 0], a[i, 1])[0, 1]) / 2
        return stay / tops, np.mean(tm), np.mean(bm), rep, pred

    full = np.mean([stats(np.arange(n)) for _ in range(TIES)], axis=0)
    bs = np.array([stats(rng.integers(0, n, n)) for _ in range(2000)])
    lo, hi = np.percentile(bs, 2.5, axis=0), np.percentile(bs, 97.5, axis=0)
    diff = bs[:, 1] - bs[:, 2]
    names = ("stay", "most_pen_margin", "least_pen_margin", "repeat_r", "predicts_r")
    out = {"n": n, "pen_per_game": round(float(np.mean(np.r_[a[:, 0], b[:, 0]])), 2), "tie_breaks": TIES}
    for j, nm in enumerate(names):
        out[nm] = round(float(full[j]), 3); out[nm + "_lo"] = round(float(lo[j]), 3); out[nm + "_hi"] = round(float(hi[j]), 3)
    out["margin_gap"] = round(float(full[1] - full[2]), 2)
    out["margin_gap_lo"] = round(float(np.percentile(diff, 2.5)), 2); out["margin_gap_hi"] = round(float(np.percentile(diff, 97.5)), 2)
    return out


def coach_change(seas, coach):
    per = {k: np.mean([x[1] for x in v]) for k, v in seas.items()}
    same, new = [], []
    for (y, t), p in per.items():
        if (y + 1, t) in per and (y, t) in coach and (y + 1, t) in coach:
            (same if coach[(y, t)] == coach[(y + 1, t)] else new).append((p, per[(y + 1, t)], y))
    out = {}
    for nm, s in (("same", same), ("new", new)):
        # center within season so league-wide officiating shifts do not count as persistence
        x = np.array([v[0] for v in s]); y2 = np.array([v[1] for v in s]); yr = np.array([v[2] for v in s])
        out[nm] = (x, y2, yr)
    allx = np.r_[out["same"][0], out["new"][0]]; ally = np.r_[out["same"][1], out["new"][1]]; allyr = np.r_[out["same"][2], out["new"][2]]
    mx = {yy: allx[allyr == yy].mean() for yy in set(allyr)}; my = {yy: ally[allyr == yy].mean() for yy in set(allyr)}

    def r(x, y2, yr):
        return np.corrcoef(x - np.array([mx[v] for v in yr]), y2 - np.array([my[v] for v in yr]))[0, 1]

    res = {}
    bsd = []
    boots = {}
    for nm in ("same", "new"):
        x, y2, yr = out[nm]; n = len(x)
        bb = []
        for _ in range(2000):
            i = rng.integers(0, n, n); bb.append(r(x[i], y2[i], yr[i]))
        boots[nm] = np.array(bb)
        res[nm] = dict(n=n, r=round(float(r(x, y2, yr)), 3),
                       lo=round(float(np.percentile(bb, 2.5)), 3), hi=round(float(np.percentile(bb, 97.5)), 3))
    # counts: most-penalized quarter (within season) one year -> still there next year
    years = sorted(set(k[0] for k in per))

    def flags(ks, jit):
        q1 = {yy: np.quantile([per[k] + jit[k] for k in per if k[0] == yy], .75) for yy in years}
        top = [k for k in ks if per[k] + jit[k] >= q1[k[0]]]
        return [per[(k[0] + 1, k[1])] + jit[(k[0] + 1, k[1])] >= q1[k[0] + 1] for k in top]
    keys_same = [(y, t) for (y, t) in per if (y + 1, t) in per and (y, t) in coach and (y + 1, t) in coach and coach[(y, t)] == coach[(y + 1, t)]]
    keys_new = [(y, t) for (y, t) in per if (y + 1, t) in per and (y, t) in coach and (y + 1, t) in coach and coach[(y, t)] != coach[(y + 1, t)]]
    for nm, ks in (("same", keys_same), ("new", keys_new)):
        draws = [flags(ks, {k: rng.uniform(0, 1e-6) for k in per}) for _ in range(200)]
        st = draws[0]
        bb = [np.mean(rng.choice(draws[j % 200], len(draws[j % 200]))) for j in range(2000)]
        res[nm].update(top_n=round(float(np.mean([len(d) for d in draws])), 1),
                       stayed=round(float(np.mean([sum(d) for d in draws])), 1),
                       stay=round(float(np.mean([np.mean(d) for d in draws])), 3),
                       stay_lo=round(float(np.percentile(bb, 2.5)), 3), stay_hi=round(float(np.percentile(bb, 97.5)), 3))
    d = boots["same"] - boots["new"]
    res["diff_lo"], res["diff_hi"] = round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)
    return res


def main():
    seas, coach = nfl_games()
    res = {"nfl": split_half(seas), "nfl_coach": coach_change(seas, coach),
           "nfl_seasons": [2006, 2025]}
    cf = cfb_games()
    res["cfb"] = split_half(cf); res["cfb_seasons"] = sorted({k[0] for k in cf})
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
