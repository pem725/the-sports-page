#!/usr/bin/env python3
"""Within one NFL season, which team numbers carry over from half to half?

    python3 research/split-half/analyze.py            # writes results.json

THE DESIGN. Each team-season's games are split by ALTERNATING game (1st, 3rd, 5th
... against 2nd, 4th, 6th ...), not first half against second, so injuries,
weather and trades fall evenly on both sides. For each stat we ask two things:

  repeat   -- does a team's number in one half match its number in the other?
              (Pearson r across team-seasons). A stat that is about the team
              repeats; a stat that is mostly bounce does not.
  predicts -- does the number in one half track the team's SCORING MARGIN in the
              other half? Averaged over both directions (A->B and B->A).

95% ranges are a bootstrap over team-seasons (2,000 draws, fixed seed).
Plus a count a reader can hold: of the teams in the top quarter for a stat in
one half, how many were in the top quarter in the other half? (A coin would put
1 in 4 there.)

Data: nflverse play-by-play, regular season, cached at
~/.cache/sports-page/nflverse/pbp/ (never committed). Only results.json is kept.
Offensive stats count run and pass plays only (sacks are pass plays in nflverse),
so fumbles on returns are left out.
"""
import csv, gzip, json, pathlib
from collections import defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
CACHE = pathlib.Path.home() / ".cache/sports-page/nflverse/pbp/play_by_play_{}.csv.gz"
YEARS = range(2006, 2026)
F = lambda v: float(v) if v not in ("", "NA") else 0.0


def load():
    G = defaultdict(lambda: defaultdict(float))
    info = {}
    for y in YEARS:
        with gzip.open(str(CACHE).format(y), "rt") as f:
            for r in csv.DictReader(f):
                if r["season_type"] != "REG":
                    continue
                gid = r["game_id"]; h, a = r["home_team"], r["away_team"]
                info[gid] = (y, int(r["week"]), h, a, F(r["home_score"]), F(r["away_score"]))
                G[(y, h, gid)]; G[(y, a, gid)]
                if r["play_type"] in ("pass", "run") and r["posteam"] and r["defteam"]:
                    go = G[(y, r["posteam"], gid)]; gd = G[(y, r["defteam"], gid)]
                    yd = F(r["yards_gained"])
                    go["op"] += 1; go["oy"] += yd; gd["dp"] += 1; gd["dy"] += yd
                    go["int"] += F(r["interception"]); go["fum"] += F(r["fumble"])
                    go["fl"] += F(r["fumble_lost"])
                if r["penalty"] == "1" and r["penalty_team"]:
                    G[(y, r["penalty_team"], gid)]["pen"] += 1
    seas = defaultdict(list)
    for (y, t, gid), g in G.items():
        _, wk, h, a, hs, as_ = info[gid]
        g["margin"] = (hs - as_) if t == h else (as_ - hs)
        seas[(y, t)].append((wk, g))
    return seas


def summ(gs):
    # raw counts ride along so the totals can be reported
    s = defaultdict(float)
    for g in gs:
        for k, v in g.items():
            s[k] += v
    n = len(gs)
    return dict(net_ypp=s["oy"] / s["op"] - s["dy"] / s["dp"], margin=s["margin"] / n,
                giveaways=(s["int"] + s["fl"]) / n, ints=s["int"] / n,
                fumbles=s["fum"] / n, fum_lost=s["fl"] / n,
                lost_share=(s["fl"] / s["fum"]) if s["fum"] else np.nan,
                penalties=s["pen"] / n, _fum=s["fum"], _fl=s["fl"], _games=n)


def main():
    seas = load()
    A, B = [], []
    for k, lst in seas.items():
        lst.sort(key=lambda x: x[0]); gs = [g for _, g in lst]
        A.append(summ(gs[0::2])); B.append(summ(gs[1::2]))
    stats = [k for k in A[0] if not k.startswith("_")]; n = len(A)
    a = {s: np.array([x[s] for x in A]) for s in stats}
    b = {s: np.array([x[s] for x in B]) for s in stats}
    rng = np.random.default_rng(20261231)
    idx = [rng.integers(0, n, n) for _ in range(2000)]
    # per-game counts tie a lot (fumbles lost: 0.25, 0.5 ...). Break ties at random so
    # "top quarter" is exactly a quarter and chance really is 25 in 100. The point estimate
    # averages 200 tie-breaks; each bootstrap draw takes a fresh one.

    def rep(s, i=slice(None)):
        x, y = a[s][i], b[s][i]; m = ~(np.isnan(x) | np.isnan(y))
        return np.corrcoef(x[m], y[m])[0, 1]

    def pred(s, i=slice(None)):
        out = []
        for x, y in ((a[s][i], b["margin"][i]), (b[s][i], a["margin"][i])):
            m = ~np.isnan(x); out.append(np.corrcoef(x[m], y[m])[0, 1])
        return float(np.mean(out))

    def topq(s, i=slice(None)):
        # of top-quarter teams in one half, share in top quarter of the other (both directions)
        hits = tot = 0
        ja, jb = rng.uniform(0, 1e-6, n), rng.uniform(0, 1e-6, n)
        for x, y in (((a[s] + ja)[i], (b[s] + jb)[i]), ((b[s] + jb)[i], (a[s] + ja)[i])):
            m = ~(np.isnan(x) | np.isnan(y)); x, y = x[m], y[m]
            qx, qy = np.quantile(x, .75), np.quantile(y, .75)
            top = x >= qx; hits += int((y[top] >= qy).sum()); tot += int(top.sum())
        return hits / tot

    res = {"n_team_seasons": n, "first_season": YEARS[0], "last_season": YEARS[-1], "stats": {}}
    for s in stats:
        rb = [rep(s, i) for i in idx]; pb = [pred(s, i) for i in idx]; tb = [topq(s, i) for i in idx]
        res["stats"][s] = dict(
            repeat=round(float(rep(s)), 3),
            repeat_lo=round(float(np.percentile(rb, 2.5)), 3), repeat_hi=round(float(np.percentile(rb, 97.5)), 3),
            predicts=round(pred(s), 3),
            predicts_lo=round(float(np.percentile(pb, 2.5)), 3), predicts_hi=round(float(np.percentile(pb, 97.5)), 3),
            topq_stay=round(float(np.mean([topq(s) for _ in range(200)])), 3),
            topq_lo=round(float(np.percentile(tb, 2.5)), 3), topq_hi=round(float(np.percentile(tb, 97.5)), 3),
            mean_per_game=round(float(np.nanmean(np.r_[a[s], b[s]])), 3))
    # margin in the other half for top- vs bottom-quarter teams on each half's net ypp / fumbles lost
    for s in ("net_ypp", "fum_lost", "fumbles"):
        top, bot = [], []
        for x, y in ((a[s], b["margin"]), (b[s], a["margin"])):
            top += list(y[x >= np.quantile(x, .75)]); bot += list(y[x <= np.quantile(x, .25)])
        res["stats"][s]["other_margin_top"] = round(float(np.mean(top)), 2)
        res["stats"][s]["other_margin_bot"] = round(float(np.mean(bot)), 2)
    # whether a fumble is lost: teams that lost the biggest share in one half, the other half
    fum = np.array([x["_fum"] for x in A]); fl = np.array([x["_fl"] for x in A])
    fum2 = np.array([x["_fum"] for x in B]); fl2 = np.array([x["_fl"] for x in B])
    hi_this, hi_other, lo_this, lo_other = [], [], [], []
    for (f1, l1, f2, l2) in ((fum, fl, fum2, fl2), (fum2, fl2, fum, fl)):
        sh = np.where(f1 > 0, l1 / np.maximum(f1, 1), np.nan); ok = (f1 >= 4) & (f2 > 0)
        q3, q1 = np.nanquantile(sh[ok], .75), np.nanquantile(sh[ok], .25)
        t = ok & (sh >= q3); u = ok & (sh <= q1)
        hi_this.append(l1[t].sum() / f1[t].sum()); hi_other.append(l2[t].sum() / f2[t].sum())
        lo_this.append(l1[u].sum() / f1[u].sum()); lo_other.append(l2[u].sum() / f2[u].sum())
    tot_f = int(fum.sum() + fum2.sum()); tot_l = int(fl.sum() + fl2.sum())
    games = int(sum(x["_games"] for x in A) + sum(x["_games"] for x in B))
    res["lost_share"] = dict(total_fumbles=tot_f, total_lost=tot_l, overall=round(tot_l / tot_f, 3),
                             unlucky_this=round(float(np.mean(hi_this)), 3), unlucky_other=round(float(np.mean(hi_other)), 3),
                             lucky_this=round(float(np.mean(lo_this)), 3), lucky_other=round(float(np.mean(lo_other)), 3),
                             fumbles_per_half=round(tot_f / (2 * n), 1), team_games=games)
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    for s, v in res["stats"].items():
        print(f"{s:11s} rep {v['repeat']:.2f} ({v['repeat_lo']:.2f},{v['repeat_hi']:.2f})  "
              f"pred {v['predicts']:.2f} ({v['predicts_lo']:.2f},{v['predicts_hi']:.2f})  "
              f"topq {v['topq_stay']:.2f}  mean {v['mean_per_game']:.2f}")
    print("n", n)


if __name__ == "__main__":
    main()
