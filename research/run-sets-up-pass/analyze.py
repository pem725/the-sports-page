#!/usr/bin/env python3
"""Does running the ball well make a team pass better?  NFL.

    python3 research/run-sets-up-pass/analyze.py      # writes results.json

The editor's question (2027-01-01): a team that can run the ball controls the clock,
and running well should also open up chunk plays and a higher average per play.

Game script is the trap: teams run MORE once they lead (Issue #181's cousin, #158:
time of possession predicts nothing once the score is known). So every measure here
uses NEUTRAL plays only: 1st or 2nd down, quarters 1-3, score within 7, win
probability between 20 and 80 in 100, no two-point tries. Efficiency, never volume.

  runs       designed runs: rush == 1 and not a QB dropback (scrambles excluded)
  dropbacks  qb_dropback == 1 (passes, sacks, scrambles)
  success    nflverse `success` (EPA > 0); chunk = 20+ yards gained

TEST 1, split half (2006-2025). Each team-season split by alternating games. In the
other half, does run success add anything to pass efficiency (EPA per dropback)
once we know how well the team passed in this half?  Regression, both directions,
standardized; ranges by team-season bootstrap (2,000).
TEST 2, play action (FTN charting via nflverse, 2022-2025). Per team-season, the
play-action boost = EPA per play-action dropback minus EPA per other dropback.
Is it bigger for teams that run well (run success rate)?  Also at team-game level.
TEST 3, chunk plays: share of neutral runs and dropbacks that gain 20+ yards.

Data stays in ~/.cache/sports-page/nflverse/ (never committed); results.json is kept.
"""
import csv, gzip, json, pathlib
from collections import defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
C = pathlib.Path.home() / ".cache/sports-page/nflverse"
F = lambda v: float(v) if v not in ("", "NA") else None
rng = np.random.default_rng(20270101)


def neutral(r):
    try:
        return (r["season_type"] == "REG" and r["down"] in ("1", "2") and r["qtr"] in ("1", "2", "3")
                and r["two_point_attempt"] != "1" and abs(float(r["score_differential"])) <= 7
                and 0.2 <= float(r["wp"]) <= 0.8)
    except (ValueError, KeyError):
        return False


def load(years, pa=None):
    G = defaultdict(lambda: defaultdict(float))     # (season, team, game) -> sums
    chunk = defaultdict(float)
    for y in years:
        with gzip.open(C / f"pbp/play_by_play_{y}.csv.gz", "rt") as f:
            for r in csv.DictReader(f):
                if not neutral(r) or not r["posteam"]:
                    continue
                epa, yd = F(r["epa"]), F(r["yards_gained"]) or 0.0
                if epa is None:
                    continue
                g = G[(y, r["posteam"], r["game_id"])]
                g["week"] = int(r["week"])
                if r["qb_dropback"] == "1":
                    g["db"] += 1; g["db_epa"] += epa; chunk["db"] += 1; chunk["db20"] += yd >= 20
                    if pa is not None:
                        flag = pa.get((r["game_id"], r["play_id"]))
                        if flag is not None:
                            k = "pa" if flag else "npa"
                            g[k] += 1; g[k + "_epa"] += epa; g[k + "_yds"] += yd
                elif r["rush"] == "1":
                    g["ru"] += 1; g["ru_succ"] += float(r["success"] or 0); g["ru_epa"] += epa
                    chunk["ru"] += 1; chunk["ru20"] += yd >= 20
    return G, chunk


def seasons(G):
    S = defaultdict(list)
    for (y, t, gid), g in G.items():
        S[(y, t)].append(g)
    return S


def agg(gs, keys):
    s = defaultdict(float)
    for g in gs:
        for k in keys:
            s[k] += g.get(k, 0.0)
    return s


def z(x):
    return (x - x.mean()) / x.std()


def boot_beta(X, y, n=2000):
    X1 = np.c_[np.ones(len(y)), X]
    full = np.linalg.lstsq(X1, y, rcond=None)[0][1:]
    bs = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        bs.append(np.linalg.lstsq(X1[i], y[i], rcond=None)[0][1:])
    bs = np.array(bs)
    return full, np.percentile(bs, 2.5, axis=0), np.percentile(bs, 97.5, axis=0)


def test1():
    G, chunk = load(range(2006, 2026))
    rows = []
    for k, gs in seasons(G).items():
        gs = sorted(gs, key=lambda g: g["week"])
        h = []
        for half in (gs[0::2], gs[1::2]):
            s = agg(half, ("db", "db_epa", "ru", "ru_succ", "ru_epa"))
            h.append((s["ru_succ"] / s["ru"], s["ru_epa"] / s["ru"], s["db_epa"] / s["db"]))
        rows.append(h)
    A = np.array([r[0] for r in rows]); B = np.array([r[1] for r in rows])
    out = {"n": len(rows)}
    # pass in the other half ~ pass here + run success here (both directions pooled)
    X = np.r_[np.c_[z(A[:, 2]), z(A[:, 0])], np.c_[z(B[:, 2]), z(B[:, 0])]]
    y = np.r_[z(B[:, 2]), z(A[:, 2])]
    b, lo, hi = boot_beta(X, y)
    out["pass_on_pass"] = [round(float(v), 3) for v in (b[0], lo[0], hi[0])]
    out["pass_on_run"] = [round(float(v), 3) for v in (b[1], lo[1], hi[1])]
    # reverse: run in the other half ~ run here + pass here
    X = np.r_[np.c_[z(A[:, 0]), z(A[:, 2])], np.c_[z(B[:, 0]), z(B[:, 2])]]
    y = np.r_[z(B[:, 0]), z(A[:, 0])]
    b, lo, hi = boot_beta(X, y)
    out["run_on_run"] = [round(float(v), 3) for v in (b[0], lo[0], hi[0])]
    out["run_on_pass"] = [round(float(v), 3) for v in (b[1], lo[1], hi[1])]
    # simple same-half correlation of run success and pass EPA
    out["same_half_r"] = round(float(np.corrcoef(np.r_[A[:, 0], B[:, 0]], np.r_[A[:, 2], B[:, 2]])[0, 1]), 3)
    out["chunk"] = dict(runs=int(chunk["ru"]), runs20=int(chunk["ru20"]), dbs=int(chunk["db"]), dbs20=int(chunk["db20"]))
    return out


def test2():
    pa = {}
    for y in range(2022, 2026):
        with open(C / f"ftn/ftn_charting_{y}.csv") as f:
            for r in csv.DictReader(f):
                v = r["is_play_action"].strip().upper()
                if v in ("TRUE", "FALSE", "1", "0"):
                    pa[(r["nflverse_game_id"], str(int(float(r["nflverse_play_id"]))))] = v in ("TRUE", "1")
    G, _ = load(range(2022, 2026), pa)
    seas = []
    for k, gs in seasons(G).items():
        s = agg(gs, ("pa", "pa_epa", "npa", "npa_epa", "ru", "ru_succ", "pa_yds", "npa_yds"))
        if s["pa"] >= 30 and s["npa"] >= 100:
            seas.append((s["ru_succ"] / s["ru"], s["pa_epa"] / s["pa"] - s["npa_epa"] / s["npa"], s["pa"] / (s["pa"] + s["npa"]),
                         s["pa_epa"] / s["pa"], s["npa_epa"] / s["npa"],
                         s["pa_yds"] / s["pa"] - s["npa_yds"] / s["npa"], s["pa_yds"] / s["pa"], s["npa_yds"] / s["npa"]))
    S = np.array(seas); n = len(S)
    r = np.corrcoef(S[:, 0], S[:, 1])[0, 1]
    bs = [np.corrcoef(S[i, 0], S[i, 1])[0, 1] for i in (rng.integers(0, n, n) for _ in range(2000))]
    # top vs bottom third by run success: mean PA boost
    q1, q2 = np.quantile(S[:, 0], [1 / 3, 2 / 3])
    def grp(m, col=1):
        v = S[m, col]; b = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]
        return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), int(m.sum())]
    # team-game level: PA boost vs run success in that game (games with 3+ PA and 8+ other dropbacks, 8+ runs)
    gm = []
    for g in G.values():
        if g.get("pa", 0) >= 3 and g.get("npa", 0) >= 8 and g.get("ru", 0) >= 8:
            gm.append((g["ru_succ"] / g["ru"], g["pa_epa"] / g["pa"] - g["npa_epa"] / g["npa"]))
    GM = np.array(gm); ng = len(GM)
    rg = np.corrcoef(GM[:, 0], GM[:, 1])[0, 1]
    bg = [np.corrcoef(GM[i, 0], GM[i, 1])[0, 1] for i in (rng.integers(0, ng, ng) for _ in range(2000))]
    allpa = float(np.mean(S[:, 3])); allnpa = float(np.mean(S[:, 4]))
    return dict(n_team_seasons=n, r=round(float(r), 3), r_lo=round(float(np.percentile(bs, 2.5)), 3), r_hi=round(float(np.percentile(bs, 97.5)), 3),
                boost_top_run=grp(S[:, 0] >= q2), boost_bottom_run=grp(S[:, 0] <= q1), boost_all=round(float(S[:, 1].mean()), 3),
                boost_mid_run=grp((S[:, 0] > q1) & (S[:, 0] < q2)),
                yds_top=grp(S[:, 0] >= q2, 5), yds_mid=grp((S[:, 0] > q1) & (S[:, 0] < q2), 5), yds_bottom=grp(S[:, 0] <= q1, 5),
                yds_all=grp(S[:, 0] > -1, 5), pa_yds=round(float(S[:, 6].mean()), 2), npa_yds=round(float(S[:, 7].mean()), 2),
                yds_r=round(float(np.corrcoef(S[:, 0], S[:, 5])[0, 1]), 3),
                pa_epa=round(allpa, 3), npa_epa=round(allnpa, 3), pa_share=round(float(S[:, 2].mean()), 3),
                n_games=ng, game_r=round(float(rg), 3), game_r_lo=round(float(np.percentile(bg, 2.5)), 3), game_r_hi=round(float(np.percentile(bg, 97.5)), 3))


def main():
    res = {"test1": test1(), "test2": test2()}
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
