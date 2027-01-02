#!/usr/bin/env python3
"""Do NFL head coaches have a shelf life, and does a proven coach's record travel?

    python3 research/coach-shelf-life/analyze.py      # writes results.json

The editor's question (2027-01-02), after a WSJ column on Belichick's NFL future that ran
on jokes: evidence first. Data: nflverse games (~/.cache/sports-page/nflverse/games.csv,
never committed), regular season 1999-2025, head coach and starting QB for every game.

A coach-season = one coach's games for one team in one season (8+ games). Win share
counts ties as half. Margin = points per game.

SHELF LIFE. Tenure year = seasons with that team so far (1 = first). The raw average by
tenure year is flattered by survivors (only good coaches last), so the main measure is
WITHIN-COACH: the change in win share from one season to the next, averaged by tenure
year, among coaches who coached both seasons.

SECOND JOB. Coaches whose FIRST observed stint began in 2000 or later (so a job before
1999 is not hiding), and who later got a different team. Compare: their first-stint win
share, the new team's win share the season before he arrived, and the new team's win
share in his first three seasons there. Regression of the last on the first two, with a
bootstrap over coaches. Comparison group: first-time hires, first three seasons vs the
team's prior season.

BELICHICK: New England 1999-2023 by season, split by whether Tom Brady started.
"""
import csv, json, pathlib
from collections import defaultdict
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
G = pathlib.Path.home() / ".cache/sports-page/nflverse/games.csv"
rng = np.random.default_rng(20270102)

rows = [r for r in csv.DictReader(open(G)) if r["game_type"] == "REG" and r["home_score"] not in ("", "NA")
        and 1999 <= int(r["season"]) <= 2025]
cs = defaultdict(lambda: dict(g=0, w=0.0, m=0.0, brady=0))
team_season = defaultdict(lambda: dict(g=0, w=0.0))
for r in rows:
    y = int(r["season"]); hs, as_ = float(r["home_score"]), float(r["away_score"])
    for team, coach, pf, pa, qb in ((r["home_team"], r["home_coach"], hs, as_, r.get("home_qb_name", "")),
                                    (r["away_team"], r["away_coach"], as_, hs, r.get("away_qb_name", ""))):
        w = 1.0 if pf > pa else 0.5 if pf == pa else 0.0
        k = (coach, team, y); c = cs[k]
        c["g"] += 1; c["w"] += w; c["m"] += pf - pa; c["brady"] += "Brady" in qb and "Tom" in qb
        t = team_season[(team, y)]; t["g"] += 1; t["w"] += w
# relocated franchises keep one code per season in nflverse; map old codes to new for "prior season"
RELO = {"STL": "LA", "SD": "LAC", "OAK": "LV"}
def tkey(team): return RELO.get(team, team)
ts = defaultdict(lambda: dict(g=0, w=0.0))
for (team, y), v in team_season.items():
    t = ts[(tkey(team), y)]; t["g"] += v["g"]; t["w"] += v["w"]
def team_wp(team, y):
    v = ts.get((tkey(team), y)); return v["w"] / v["g"] if v and v["g"] else None

seasons = {k: v for k, v in cs.items() if v["g"] >= 8}
# stints: consecutive seasons, same coach, same team (franchise)
stints = defaultdict(list)
for (coach, team, y) in sorted(seasons, key=lambda k: (k[0], k[2])):
    stints[coach].append((tkey(team), y))
coach_stints = {}
for coach, lst in stints.items():
    out = []
    for team, y in lst:
        if out and out[-1]["team"] == team and y - out[-1]["years"][-1] <= 1:
            out[-1]["years"].append(y)
        else:
            out.append(dict(team=team, years=[y]))
    coach_stints[coach] = out
def wp(coach, team, y):
    for (c, t, yy), v in seasons.items():
        if c == coach and tkey(t) == team and yy == y: return v["w"] / v["g"]
WP = {(c, tkey(t), y): v["w"] / v["g"] for (c, t, y), v in seasons.items()}

res = {"seasons": [1999, 2025], "coach_seasons": len(seasons)}

# ---- shelf life
by_t, delta_t = defaultdict(list), defaultdict(list)
for coach, sts in coach_stints.items():
    for st in sts:
        left_cens = st["years"][0] == 1999
        for i, y in enumerate(st["years"]):
            if left_cens: continue
            t = i + 1
            by_t[min(t, 10)].append(WP[(coach, st["team"], y)])
            if i + 1 < len(st["years"]):
                delta_t[min(t, 9)].append(WP[(coach, st["team"], st["years"][i + 1])] - WP[(coach, st["team"], y)])
def mci(v):
    v = np.array(v); b = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]
    return [round(float(v.mean()), 4), round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4), len(v)]
res["raw_by_tenure"] = {str(t): mci(v) for t, v in sorted(by_t.items())}
res["change_by_tenure"] = {str(t): mci(v) for t, v in sorted(delta_t.items())}
# league-wide drift: next season's win share on this season's, every franchise, any coach
pairs = [(ts[(t, y)]["w"] / ts[(t, y)]["g"], ts[(t, y + 1)]["w"] / ts[(t, y + 1)]["g"]) for (t, y) in ts if (t, y + 1) in ts]
P = np.array(pairs); slope, icpt = np.polyfit(P[:, 0], P[:, 1], 1)
res["drift"] = dict(n=len(P), slope=round(float(slope), 3), intercept=round(float(icpt), 3))
resid_t = defaultdict(list)
for coach, sts in coach_stints.items():
    for st in sts:
        if st["years"][0] == 1999: continue
        for i, y in enumerate(st["years"][:-1]):
            now, nxt = WP[(coach, st["team"], y)], WP[(coach, st["team"], st["years"][i + 1])]
            resid_t[min(i + 1, 9)].append(nxt - (icpt + slope * now))
res["resid_by_tenure"] = {str(t): mci(v) for t, v in sorted(resid_t.items())}
early = [x for t, v in resid_t.items() if t <= 3 for x in v]; late = [x for t, v in resid_t.items() if t >= 5 for x in v]
res["resid_early"] = mci(early); res["resid_late"] = mci(late)
# cumulative within-coach path: sum of mean changes from year 1
path, acc = {}, 0.0
for t in sorted(delta_t):
    acc += np.mean(delta_t[t]); path[str(t + 1)] = round(float(acc), 4)
res["cum_path"] = path
# how long stints last
lens = [len(st["years"]) for sts in coach_stints.values() for st in sts if st["years"][0] > 1999 and st["years"][-1] < 2025]
res["stint_len"] = dict(n=len(lens), median=float(np.median(lens)), over5=int(sum(l > 5 for l in lens)), over10=int(sum(l > 10 for l in lens)))

# ---- second job
sec, first = [], []
for coach, sts in coach_stints.items():
    if not sts or sts[0]["years"][0] < 2000: continue
    s1 = sts[0]
    y1 = s1["years"][0]; prior1 = team_wp(s1["team"], y1 - 1)
    f3 = [WP[(coach, s1["team"], y)] for y in s1["years"][:3]]
    if prior1 is not None: first.append((prior1, float(np.mean(f3))))
    later = [st for st in sts[1:] if st["team"] != s1["team"]]
    if later:
        s2 = later[0]; y2 = s2["years"][0]; prior2 = team_wp(s2["team"], y2 - 1)
        # first-job record = every season with the first franchise before the move (a return counts)
        rec1 = float(np.mean([WP[(coach, st["team"], y)] for st in sts if st["team"] == s1["team"] for y in st["years"] if y < y2]))
        new3 = float(np.mean([WP[(coach, s2["team"], y)] for y in s2["years"][:3]]))
        if prior2 is not None:
            sec.append(dict(coach=coach, first_team=s1["team"], first_years=len(s1["years"]), rec1=rec1,
                            new_team=s2["team"], start=y2, prior=prior2, new3=new3))
S = np.array([[d["rec1"], d["prior"], d["new3"]] for d in sec]); n = len(S)
X1 = np.c_[np.ones(n), S[:, 0], S[:, 1]]
beta = np.linalg.lstsq(X1, S[:, 2], rcond=None)[0]
bb = np.array([np.linalg.lstsq(X1[i], S[i, 2], rcond=None)[0] for i in (rng.integers(0, n, n) for _ in range(2000))])
res["second_job"] = dict(n=n, coef_record=[round(float(beta[1]), 3), round(float(np.percentile(bb[:, 1], 2.5)), 3), round(float(np.percentile(bb[:, 1], 97.5)), 3)],
                         coef_prior=[round(float(beta[2]), 3), round(float(np.percentile(bb[:, 2], 2.5)), 3), round(float(np.percentile(bb[:, 2], 97.5)), 3)],
                         mean_rec1=round(float(S[:, 0].mean()), 3), mean_prior=round(float(S[:, 1].mean()), 3), mean_new3=round(float(S[:, 2].mean()), 3))
good = S[S[:, 0] >= 0.55]; bad = S[S[:, 0] < 0.45]
res["second_job"]["proven"] = dict(n=len(good), rec1=round(float(good[:, 0].mean()), 3), prior=round(float(good[:, 1].mean()), 3), new3=round(float(good[:, 2].mean()), 3),
                                   improved=int((good[:, 2] > good[:, 1]).sum()), matched_old=int((good[:, 2] >= good[:, 0]).sum()))
res["second_job"]["losing"] = dict(n=len(bad), rec1=round(float(bad[:, 0].mean()), 3), prior=round(float(bad[:, 1].mean()), 3), new3=round(float(bad[:, 2].mean()), 3))
# how tenures end: stints that ended before 2025 and began after 1999, 3+ seasons
ends = []
for coach, sts in coach_stints.items():
    for st in sts:
        ys = st["years"]
        if ys[0] == 1999 or ys[-1] >= 2025 or len(ys) < 3: continue
        w = [WP[(coach, st["team"], y)] for y in ys]
        pk = int(np.argmax(w))
        ends.append(dict(len=len(ys), peak_year=pk + 1, years_after_peak=len(ys) - 1 - pk, peak=w[pk], last=w[-1], best_before_last=max(w[:-1])))
E = res["ends"] = dict(n=len(ends),
    median_after_peak=float(np.median([e["years_after_peak"] for e in ends])),
    last_below_earlier_best=int(sum(e["last"] < e["best_before_last"] for e in ends)),
    last_below_peak_by=round(float(np.mean([e["peak"] - e["last"] for e in ends])), 3),
    mean_peak=round(float(np.mean([e["peak"] for e in ends])), 3), mean_last=round(float(np.mean([e["last"] for e in ends])), 3),
    peak_in_last=int(sum(e["years_after_peak"] == 0 for e in ends)),
    peak_at_least_2_before=int(sum(e["years_after_peak"] >= 2 for e in ends)))
F = np.array(first)
res["first_time"] = dict(n=len(F), prior=round(float(F[:, 0].mean()), 3), first3=round(float(F[:, 1].mean()), 3),
                         improved=int((F[:, 1] > F[:, 0]).sum()))
res["second_job"]["list"] = sorted(sec, key=lambda d: -d["rec1"])
# retread vs first-timer: gain over the team's prior season, first three years
gs = S[:, 2] - S[:, 1]; gf = F[:, 1] - F[:, 0]
dd = [gs[rng.integers(0, len(gs), len(gs))].mean() - gf[rng.integers(0, len(gf), len(gf))].mean() for _ in range(2000)]
res["gain_compare"] = dict(second=round(float(gs.mean()), 3), first=round(float(gf.mean()), 3), diff=round(float(gs.mean() - gf.mean()), 3),
                           lo=round(float(np.percentile(dd, 2.5)), 3), hi=round(float(np.percentile(dd, 97.5)), 3),
                           second_ci=mci(gs)[1:3], first_ci=mci(gf)[1:3])
# Belichick with and without Brady: 95% range on win share by resampling seasons
def seas_ci(L):
    w = np.array([r["wins"] for r in L]); g = np.array([r["games"] for r in L])
    b = [w[i].sum() / g[i].sum() for i in (rng.integers(0, len(L), len(L)) for _ in range(2000))]
    return [round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3)]

# ---- Belichick
bb_rows = []
for (c, t, y), v in sorted(seasons.items(), key=lambda kv: kv[0][2]):
    if c == "Bill Belichick":
        bb_rows.append(dict(season=y, team=t, games=v["g"], wins=v["w"], wp=round(v["w"] / v["g"], 3), margin=round(v["m"] / v["g"], 1), brady_starts=v["brady"]))
res["belichick"] = bb_rows
wb = [r for r in bb_rows if r["brady_starts"] >= 8]; nb = [r for r in bb_rows if r["brady_starts"] < 8]
agg = lambda L: dict(seasons=len(L), wins=sum(r["wins"] for r in L), games=sum(r["games"] for r in L),
                     wp=round(sum(r["wins"] for r in L) / max(1, sum(r["games"] for r in L)), 3),
                     margin=round(sum(r["margin"] * r["games"] for r in L) / max(1, sum(r["games"] for r in L)), 1))
res["belichick_split"] = dict(with_brady=agg(wb), without_brady=agg(nb), with_ci=seas_ci(wb), without_ci=seas_ci(nb))
(HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps({k: v for k, v in res.items() if k not in ("belichick",)}, indent=1)[:5000])
for r in bb_rows: print(r)
