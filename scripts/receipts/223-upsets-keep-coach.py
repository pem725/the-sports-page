#!/usr/bin/env python3
"""Receipt for queue/223-upsets-keep-coach.html (Monday 12/7: does an upset keep a coach?).

Reads only committed files: data/cfb-team-games.csv (every FBS game 2005-25) and
data/cfb-coaches.csv, through research/coach-keep-or-fire/upsets.py, which builds a
leak-free Elo (each game's chance uses only ratings from before kickoff).

  coach-season: 2006-24, one coach all year, 10+ games, school played 8+ the next year
  upset:        a win the Elo gave under 30 in 100
  let go:       not the coach next year AND not coaching another school next year
                (coaches who left for another job are set aside: they were not let go)
"""
import collections
import csv
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research/coach-keep-or-fire"))
import upsets as U  # noqa: E402

games, _ = U.elo_games()
test = [g for g in games if g["season"] >= 2006 and g["pa"] != g["pb"]]
p = np.array([g["p"] for g in test]); y = np.array([g["pa"] > g["pb"] for g in test], float)

ts = U.team_seasons(games)
C = list(csv.DictReader(open(REPO / "data/cfb-coaches.csv")))
by_sy = collections.defaultdict(list); where = collections.defaultdict(set)
for c in C:
    by_sy[(int(c["year"]), c["school"])].append(c["coach"]); where[(int(c["year"]), c["coach"])].add(c["school"])

panel = []
for (yr, school), coaches in by_sy.items():
    if not 2006 <= yr <= 2024 or (yr, school) not in ts or len(coaches) > 1:
        continue
    t, nxt = ts[(yr, school)], ts.get((yr + 1, school))
    if t["g"] < 10 or not nxt or nxt["g"] < 8:
        continue
    coach = coaches[0]
    kept = coach in by_sy.get((yr + 1, school), [])
    moved = (not kept) and bool(where.get((yr + 1, coach), set()) - {school})
    panel.append(dict(year=yr, school=school, coach=coach, kept=kept, moved=moved,
                      wpct=t["w"] / t["g"], start=t["start"], end=t["end"], upsets=t["upsets"],
                      bad=t["bad_losses"], next12=12 * nxt["w"] / nxt["g"]))

P = {k: np.array([r[k] for r in panel], float) for k in ("kept", "moved", "wpct", "start", "end", "upsets", "bad", "next12")}
stay = P["moved"] == 0
mid = (P["wpct"] == 0.5)                         # a .500 season: 6-6 in twelve games

# (a) let go ~ record + preseason rating + upsets + bad losses, movers set aside
Xa = np.column_stack([P["wpct"], (P["start"] - 1500) / 100, P["upsets"], P["bad"]])[stay]
ya = 1 - P["kept"][stay]
ba = U.logit(Xa, ya)
x0 = np.array([1, 0.5, (np.median(P["start"][mid]) - 1500) / 100, 0, 0.0])
def letgo(b, u):
    x = x0.copy(); x[3] = u
    return 100 / (1 + math.exp(-x @ b))
rng = np.random.default_rng(7)
bb = [U.logit(Xa[i], ya[i]) for i in (rng.integers(0, len(ya), len(ya)) for _ in range(1000))]

# (b) next year's wins per 12 ~ end-of-season rating + record + upsets + bad losses, everyone
Xb = np.column_stack([np.ones(len(panel)), (P["end"] - 1500) / 100, P["wpct"], P["upsets"], P["bad"]])
fit = lambda i: np.linalg.lstsq(Xb[i], P["next12"][i], rcond=None)[0]  # noqa: E731
cb = fit(np.arange(len(panel)))
rng = np.random.default_rng(11)
bs = np.array([fit(rng.integers(0, len(panel), len(panel))) for _ in range(1000)])
z0 = np.array([1, (np.median(P["end"][mid]) - 1500) / 100, 0.5, 0, 0.0])
def nextw(b, u):
    z = z0.copy(); z[3] = u
    return z @ b
# the same question without holding the rating: record + preseason rating only
Xc = np.column_stack([np.ones(len(panel)), (P["start"] - 1500) / 100, P["wpct"], P["upsets"], P["bad"]])
fitc = lambda i: np.linalg.lstsq(Xc[i], P["next12"][i], rcond=None)[0]  # noqa: E731
cc = fitc(np.arange(len(panel)))
rng = np.random.default_rng(13)
bc = np.array([fitc(rng.integers(0, len(panel), len(panel))) for _ in range(1000)])
c0 = np.array([1, (np.median(P["start"][mid]) - 1500) / 100, 0.5, 0, 0.0])
def nextw_free(b, u):
    z = c0.copy(); z[3] = u
    return z @ b

ci = lambda a: [round(float(v), 2) for v in np.percentile(a, [2.5, 97.5])]  # noqa: E731
out = {
    "games": len(test),
    "brier": float(np.mean((p - y) ** 2)),
    "seasons": len(panel),
    "movers": int(P["moved"].sum()),
    "seasons_judged": int(stay.sum()),
    "upset_seasons_share": 100 * float(np.mean(P["upsets"] >= 1)),
    "letgo_or_per_upset": math.exp(ba[3]),
    "letgo_or_ci": [round(math.exp(v), 2) for v in np.percentile([b[3] for b in bb], [2.5, 97.5])],
    "keep_or_per_upset": math.exp(-ba[3]),
    "badloss_or": math.exp(ba[4]),
}
for u in range(4):
    out[f"letgo_{u}"] = letgo(ba, u)
    out[f"letgo_{u}_ci"] = ci([letgo(b, u) for b in bb])
    out[f"next_{u}"] = nextw(cb, u)
    out[f"next_{u}_ci"] = ci([nextw(b, u) for b in bs])
    out[f"nextfree_{u}"] = nextw_free(cc, u)
    out[f"nextfree_{u}_ci"] = ci([nextw_free(b, u) for b in bc])
out.update(next_per_upset=float(cb[3]), next_per_upset_ci=ci(bs[:, 3]),
           next_per_100elo=float(cb[1]), next_per_upset_rating_free=float(cc[3]),
           next_per_upset_rating_free_ci=ci(bc[:, 3]))

# the case in the piece: UConn 2015 under Bob Diaco
d = next(r for r in panel if r["school"] == "UConn" and r["year"] == 2015)
h = next(g for g in games if g["season"] == 2015 and {g["a"], g["b"]} == {"UConn", "Houston"})
out.update(uconn_w=round(d["wpct"] * 12), uconn_upsets=d["upsets"], uconn_kept=int(d["kept"]),
           uconn_next_w=round(d["next12"]), houston_chance=100 * (h["p"] if h["a"] == "UConn" else 1 - h["p"]))

# the 2026 case: Cincinnati under Scott Satterfield. The same Elo carried forward into the
# 2026 season from data/ypp-cfb-games.json (committed daily by ypp_ratings.py; ESPN home/away).
r26 = collections.defaultdict(lambda: 1500.0, {t: 1500 + (v - 1500) * U.CARRY for t, v in U.elo_games()[1].items()})
cin = dict(w=0, l=0, ups=0, tt=None)
wk26 = json.load(open(REPO / "data/ypp-cfb-games.json"))["weeks"]
for wk in sorted(wk26, key=int):
    for _gid, sides in wk26[wk]:
        H = next((s for s in sides if s[2] == "home"), sides[0]); A = next(s for s in sides if s is not H)
        ph = 1 / (1 + 10 ** (-(r26[H[1]] + U.HOME - r26[A[1]]) / 400))
        if H[5] == A[5]:
            continue
        for me, op, pf, pg, pp in ((H[1], A[1], H[5], A[5], ph), (A[1], H[1], A[5], H[5], 1 - ph)):
            if me == "Cincinnati":
                cin["w" if pf > pg else "l"] += 1
                if pf > pg and pp < U.UPSET_P:
                    cin["ups"] += 1
                if op == "Texas Tech":
                    cin["tt"] = 100 * pp
        y = 1.0 if H[5] > A[5] else 0.0
        wd = (r26[H[1]] + U.HOME - r26[A[1]]) if y else (r26[A[1]] - r26[H[1]] - U.HOME)
        dd = U.K * math.log(abs(H[5] - A[5]) + 1) * 2.2 / (wd * 0.001 + 2.2) * (y - ph)
        r26[H[1]] += dd; r26[A[1]] -= dd
out.update(cincy_w=cin["w"], cincy_l=cin["l"], cincy_upsets=cin["ups"], cincy_tt_chance=cin["tt"])
print(json.dumps(out))
