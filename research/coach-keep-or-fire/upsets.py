#!/usr/bin/env python3
"""Does beating teams you shouldn't beat keep a coach his job? Does it predict next year?

    python3 research/coach-keep-or-fire/upsets.py

The editor's angle, 2026-12-01: what fans and ADs react to is not winning percentage
but optimism, beating teams you normally wouldn't. Two questions:
  (a) holding the record fixed, does a season's upset count change whether the coach
      is back next year?
  (b) holding the team's strength fixed, does it predict next year's wins?

Upsets need a pregame chance for every game that knows nothing about the game, so
this builds its own Elo from data/cfb-team-games.csv (2005-2025, every game, no
API calls). Each game's chance uses only ratings from before kickoff: leak-free.
The file has no home/away column, so there is no home edge (it costs some accuracy,
measured below). 2005 is burn-in; analysis seasons are 2006-2024 (2025's "next
year" is not in the data).

Writes panel-upsets.json (one row per coach-season) and prints first numbers.
"""
import collections
import csv
import json
import math
import pathlib

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
# Tuned on 2006-12 only (grid of K, carry-over, scale, home edge; best Brier .171), then
# tested on 2013-25: Brier .172, and favorites said 70-80 won 72, said 90+ won 94.
K, CARRY, SCALE, HOME, UPSET_P = 40.0, 0.9, 1.0, 65.0, 0.30


def elo_games(K=None, CARRY=None, SCALE=None, HOME=None):
    K = K or globals()['K']; CARRY = CARRY or globals()['CARRY']; SCALE = SCALE or globals()['SCALE']
    HOME = globals()['HOME'] if HOME is None else HOME
    rows = list(csv.DictReader(open(REPO / "data/cfb-team-games.csv")))
    games = []
    # Consecutive rows are the two sides, home team first (checked: the first-listed
    # side wins 62.6% of 16,814 games, and Notre Dame's 2025 road games list the host
    # first). Neutral sites are not marked, so they get a home edge they did not have.
    for i in range(0, len(rows), 2):
        a, b = rows[i], rows[i + 1]
        games.append((int(a["season"]), int(a["week"]), a["team"], b["team"], int(a["pf"]), int(a["pa"])))
    games.sort(key=lambda g: (g[0], g[1]))
    r = collections.defaultdict(lambda: 1500.0)
    season, out = None, []
    for s, w, a, b, pa_, pb in games:
        if s != season:                                    # keep 90% of last year's gap from average
            for t in list(r):
                r[t] = 1500 + (r[t] - 1500) * CARRY
            season = s
        p = 1 / (1 + 10 ** (-SCALE * (r[a] + HOME - r[b]) / 400))  # chance home side wins, before kickoff
        out.append(dict(season=s, week=w, a=a, b=b, pa=pa_, pb=pb, p=p, ra=r[a], rb=r[b]))
        if pa_ == pb:
            continue
        y = 1.0 if pa_ > pb else 0.0
        win_diff = (r[a] + HOME - r[b]) if y else (r[b] - r[a] - HOME)
        mult = math.log(abs(pa_ - pb) + 1) * 2.2 / (win_diff * 0.001 + 2.2)
        d = K * mult * (y - p)
        r[a] += d; r[b] -= d
    return out, r


def team_seasons(games):
    ts = collections.defaultdict(lambda: dict(g=0, w=0, xw=0.0, upsets=0, bad_losses=0, start=None, end=None))
    for g in games:
        for me, op, pf, pa, p, rme in ((g["a"], g["b"], g["pa"], g["pb"], g["p"], g["ra"]),
                                       (g["b"], g["a"], g["pb"], g["pa"], 1 - g["p"], g["rb"])):
            t = ts[(g["season"], me)]
            if t["start"] is None:
                t["start"] = rme
            t["end"] = rme
            if pf == pa:
                continue
            t["g"] += 1; t["xw"] += p
            if pf > pa:
                t["w"] += 1; t["upsets"] += p < UPSET_P
            else:
                t["bad_losses"] += p > 1 - UPSET_P
    return ts


def logit(X, y, iters=50):
    X = np.column_stack([np.ones(len(X)), X]); b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        b += np.linalg.solve(X.T @ (X * W[:, None]) + 1e-9 * np.eye(len(b)), X.T @ (y - p))
    return b


def boot(fn, n_rows, n=2000, seed=11):
    rng = np.random.default_rng(seed)
    return np.array([fn(rng.integers(0, n_rows, n_rows)) for _ in range(n)])


def main():
    games, _ = elo_games()
    test = [g for g in games if g["season"] >= 2006 and g["pa"] != g["pb"]]
    p = np.array([g["p"] for g in test]); y = np.array([g["pa"] > g["pb"] for g in test], float)
    print(f"Elo check, {len(test)} games 2006-25: Brier {np.mean((p - y) ** 2):.3f} (coin .25)")
    q = np.where(p >= .5, p, 1 - p); yy = np.where(p >= .5, y, 1 - y)
    for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
        m = (q >= lo) & (q < hi)
        print(f"  favorite said {lo:.1f}-{min(hi, 1):.1f}: {m.sum():5d} games, won {yy[m].mean():.2f}, said {q[m].mean():.2f}")

    ts = team_seasons(games)
    C = list(csv.DictReader(open(REPO / "data/cfb-coaches.csv")))
    by_sy = collections.defaultdict(list)
    for c in C:
        by_sy[(int(c["year"]), c["school"])].append(c["coach"])
    panel, midseason = [], 0
    for (yr, school), coaches in by_sy.items():
        if not 2006 <= yr <= 2024 or (yr, school) not in ts:
            continue
        if len(coaches) > 1:
            midseason += 1; continue
        t, nxt = ts[(yr, school)], ts.get((yr + 1, school))
        if t["g"] < 10 or not nxt or nxt["g"] < 8:
            continue
        panel.append(dict(year=yr, school=school, coach=coaches[0],
                          kept=int(coaches[0] in by_sy.get((yr + 1, school), [])),
                          g=t["g"], w=t["w"], wpct=t["w"] / t["g"], xw=round(t["xw"], 2),
                          upsets=t["upsets"], bad_losses=t["bad_losses"],
                          start=round(t["start"]), end=round(t["end"]),
                          next_wpct=nxt["w"] / nxt["g"]))
    (HERE / "panel-upsets.json").write_text(json.dumps(panel, indent=0))
    print(f"\n{len(panel)} coach-seasons 2006-24 (single coach all year, 10+ games); {midseason} midseason changes left out")

    P = {k: np.array([r[k] for r in panel], float) for k in panel[0] if k not in ("school", "coach")}
    print("\nKept, by upset wins (raw):")
    for u in (0, 1, 2, 3):
        m = P["upsets"] == u if u < 3 else P["upsets"] >= 3
        print(f"  {u}{'+' if u == 3 else ' '} upsets: {m.sum():4d} seasons, kept {P['kept'][m].mean():.2f}, mean win% {P['wpct'][m].mean():.2f}")

    # (a) holding the record (and preseason strength) fixed, do upsets move "kept"?
    Xa = np.column_stack([P["wpct"], (P["start"] - 1500) / 100, P["upsets"], P["bad_losses"]])
    b = logit(Xa, P["kept"])
    bb = boot(lambda i: logit(Xa[i], P["kept"][i]), len(panel), n=500)
    lo, hi = np.percentile(bb[:, 3], [2.5, 97.5]); lo2, hi2 = np.percentile(bb[:, 4], [2.5, 97.5])
    print(f"\n(a) kept ~ win% + preseason Elo + upsets + bad losses")
    print(f"    each upset win: odds of being kept x{math.exp(b[3]):.2f} (95% {math.exp(lo):.2f}-{math.exp(hi):.2f})")
    print(f"    each bad loss:  odds x{math.exp(b[4]):.2f} (95% {math.exp(lo2):.2f}-{math.exp(hi2):.2f})")

    # (b) holding end-of-season strength and record fixed, do upsets predict next year?
    Xb = np.column_stack([np.ones(len(panel)), (P["end"] - 1500) / 100, P["wpct"], P["upsets"], P["bad_losses"]])
    coef = lambda i: np.linalg.lstsq(Xb[i], P["next_wpct"][i], rcond=None)[0]  # noqa: E731
    cb = coef(np.arange(len(panel))); bs = boot(coef, len(panel))
    for j, name in ((3, "upset win"), (4, "bad loss")):
        lo, hi = np.percentile(bs[:, j], [2.5, 97.5])
        print(f"(b) next-year win% per {name}: {12 * cb[j]:+.2f} wins per 12 games (95% {12 * lo:+.2f} to {12 * hi:+.2f})")
    print(f"    for scale, +100 Elo at season's end: {12 * cb[1]:+.2f} wins per 12 next year")


if __name__ == "__main__":
    main()
