"""At 27, how far along is a hitter?  (Issue for Tue 2026-12-29.)

Source: MLB Stats API season hitting lines 1901-2026 with the API's own season
age, cached in research/constructs/baseball-hitting/data/raw/h{year}.json (not in
git; build_stands.py fetches them). One row per player-season: when a player
changed teams the largest split (the season total) is kept.

"Bases" = total bases + walks + hit-by-pitch: every base a batter earned himself.

Writes research/at-27/aggregates.json, which git keeps and the receipt reads.
"""
import json, os, random, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "constructs", "baseball-hitting", "data", "raw")
FIRST, LAST = 1901, 2026
FINISHED_BY = 2020          # careers whose last season is 2020 or earlier
# A career with a 1901 season may have begun in the 1800s, outside the data: dropped.

season = {}                 # (pid, year) -> (age, pa, bases)
names = {}
for y in range(FIRST, LAST + 1):
    for s in json.load(open(os.path.join(RAW, f"h{y}.json")))["stats"][0]["splits"]:
        t, pid = s["stat"], s["player"]["id"]
        if t.get("age") is None: continue
        pa = t.get("plateAppearances", 0) or 0
        b = (t.get("totalBases", 0) or 0) + (t.get("baseOnBalls", 0) or 0) + (t.get("hitByPitch", 0) or 0)
        if (pid, y) not in season or pa > season[(pid, y)][1]:
            season[(pid, y)] = (int(t["age"]), pa, b)
        names[pid] = s["player"].get("fullName", str(pid))

# A. the whole league: share of all bases, by age, resampling seasons for the range
by_year_age = defaultdict(lambda: defaultdict(float))
for (pid, y), (age, pa, b) in season.items():
    by_year_age[y][age] += b
years = sorted(by_year_age)
def shares(ys):
    tot = defaultdict(float)
    for y in ys:
        for a, b in by_year_age[y].items(): tot[a] += b
    T = sum(tot.values())
    return {a: tot[a] / T for a in tot}
base = shares(years)
random.seed(1229)
boot = [shares([random.choice(years) for _ in years]) for _ in range(2000)]
ages = list(range(20, 41))
league = {}
for a in ages:
    v = sorted(b.get(a, 0.0) for b in boot)
    league[a] = {"share": base.get(a, 0.0), "lo": v[49], "hi": v[1949]}
upto27 = sum(v for a, v in base.items() if a <= 27)
v = sorted(sum(x for a, x in b.items() if a <= 27) for b in boot)
mode_age = max(base, key=base.get)

# B. careers: everyone who was a regular (300+ PA) at 27 and has finished
career = defaultdict(list)
for (pid, y), r in season.items(): career[pid].append((y,) + r)
ahead, ahead_long = [], []
peak_ages = []
for pid, rows in career.items():
    last, first = max(r[0] for r in rows), min(r[0] for r in rows)
    if last > FINISHED_BY or first == FIRST: continue   # unfinished, or began before 1901
    tot = sum(r[3] for r in rows)
    pa_tot = sum(r[2] for r in rows)
    at27 = [r for r in rows if r[1] == 27]
    if at27 and max(r[2] for r in at27) >= 300 and tot > 0:
        frac = sum(r[3] for r in rows if r[1] >= 28) / tot
        ahead.append(frac)
        if pa_tot >= 5000: ahead_long.append((frac, pid, pa_tot))
    if pa_tot >= 5000:
        best = max(rows, key=lambda r: r[3])
        peak_ages.append(best[1])

def boot_median(x):
    m = sorted(st.median([random.choice(x) for _ in x]) for _ in range(2000))
    return m[49], m[1949]
lo, hi = boot_median(ahead)
pk = sorted(peak_ages)
late = sorted(ahead_long, reverse=True)[:8]

out = {
 "seasons": f"{FIRST}-{LAST}", "player_seasons": len(season),
 "league_share_by_age": league,
 "league_upto27": upto27, "league_upto27_ci": [v[49], v[1949]],
 "league_mode_age": mode_age,
 "regulars_at27_n": len(ahead),
 "regulars_at27_median_ahead": st.median(ahead), "regulars_at27_median_ahead_ci": [lo, hi],
 "regulars_at27_half_or_more_ahead": sum(f >= 0.5 for f in ahead) / len(ahead),
 "long_n": len(ahead_long),
 "long_median_ahead": st.median([f for f, _, _ in ahead_long]),
 "peak_n": len(pk), "peak_median_age": st.median(pk),
 "peak_share_27_or_later": sum(a >= 27 for a in pk) / len(pk),
 "peak_share_at_27": sum(a == 27 for a in pk) / len(pk),
 "peak_age_counts": {a: pk.count(a) for a in range(min(pk), max(pk) + 1)},
 "late_bloomers": [{"name": names[p], "pid": p, "pa": n, "ahead": f} for f, p, n in late],
}
# named players, from the same rows the averages use
def player(pid):
    rows = career[pid]; tot = sum(r[3] for r in rows)
    r27 = [r for r in rows if r[1] == 27][0]
    return {"name": names[pid], "bases": tot, "ahead": sum(r[3] for r in rows if r[1] >= 28) / tot,
            "first_year": min(r[0] for r in rows), "first_age": min(rows)[1], "year27": r27[0], "pa27": r27[2], "bases27": r27[3]}
out["players"] = {str(p): player(p) for p in (115135, 118365, 400085)}
json.dump(out, open(os.path.join(HERE, "aggregates.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "league_share_by_age"}, indent=1))
