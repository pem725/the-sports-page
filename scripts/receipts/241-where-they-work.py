#!/usr/bin/env python3
"""Receipt for queue/241-where-they-work.html.

Reads two frozen nflverse files committed under research/where-they-work/:
  roster_2026.csv   weekly 2026 rosters (fetched 2026-12-28; latest week 16)
  draft_picks.csv   every draft pick since 1980 (fetched 2026-12-28)

Prints one JSON object. `--figure` prints the per-team rows for the chart.

Rules:
  * A player counts once, at his latest roster week, if his status is ACT
    (active), RES (reserve/injured), INA (inactive) or DEV (practice squad).
  * A player counts for EVERY school in his college field ("Notre Dame;
    Northwestern" counts for both): a transfer went through both programs.
  * "Random placement": the 190 players from the four schools are dropped on the
    32 teams with chance proportional to each team's roster size. 20,000 draws,
    seed 1228.
  * Careers: players drafted 2000-2020, so nearly all careers are finished.
    Years = last season - draft season + 1. 95% ranges are Wilson intervals.
"""
import csv, json, math, pathlib, random, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / "research/where-they-work"
SCHOOLS = {"Notre Dame": "nd", "Wisconsin": "wis", "Penn State": "psu", "Virginia Tech": "vt"}
DRAFT_NAME = {"Notre Dame": "Notre Dame", "Wisconsin": "Wisconsin",
              "Penn State": "Penn St.", "Virginia Tech": "Virginia Tech"}
LIVE = {"ACT", "RES", "INA", "DEV"}

def colleges(r): return {c.strip() for c in r["college"].split(";") if c.strip()}

last = {}
for r in csv.DictReader(open(D / "roster_2026.csv")):
    k = r["gsis_id"] or r["full_name"]
    if k not in last or int(r["week"]) > int(last[k]["week"]):
        last[k] = r
P = [r for r in last.values() if r["status"] in LIVE]
size = Counter(r["team"] for r in P)
teams = sorted(size); w = [size[t] for t in teams]

allc = Counter(c for r in P for c in colleges(r))
order = sorted(allc.items(), key=lambda x: (-x[1], x[0]))
rank = {c: 1 + sum(m > n for _, m in order) for c, n in order}  # ties share a rank

out = {"players_all": len(P), "schools_all": len(allc), "n_teams": len(teams)}
rng = random.Random(1228); N = 20000
for s, k in SCHOOLS.items():
    G = [r for r in P if s in colleges(r)]
    tc = Counter(r["team"] for r in G)
    sims = [max(Counter(rng.choices(teams, w, k=len(G))).values()) for _ in range(N)]
    sims.sort()
    out[f"{k}_n"] = len(G); out[f"{k}_rank"] = rank[s]; out[f"{k}_teams"] = len(tc)
    out[f"{k}_max"] = max(tc.values()); out[f"{k}_max_chance"] = sims[N // 2]
    out[f"{k}_none"] = len(teams) - len(tc)

G4 = [r for r in P if colleges(r) & set(SCHOOLS)]
tc4 = Counter(r["team"] for r in G4)
share = len(G4) / len(P)
out["four_n"] = len(G4)
top_team, top_n = tc4.most_common(1)[0]
out["top_team"] = top_team; out["top_n"] = top_n
out["top_exp"] = round(size[top_team] * share, 1)
out["second_n"] = tc4.most_common(2)[1][1]
out["fewest_team"], out["fewest_n"] = min(tc4.items(), key=lambda x: (x[1], x[0]))

draws = [Counter(rng.choices(teams, w, k=len(G4))) for _ in range(N)]
named = sum(d[top_team] >= top_n for d in draws) / N
anyteam = sum(max(d.values()) >= top_n for d in draws) / N
out["named_1_in"] = round(1 / named, -1) if named else None
out["any_per100"] = round(100 * anyteam)

# 95% band per team under random placement, and how many teams leave it
band = {}
for t in teams:
    v = sorted(d[t] for d in draws)
    band[t] = (v[int(.025 * N)], v[int(.975 * N) - 1])
above = [t for t in teams if tc4[t] > band[t][1]]
below = [t for t in teams if tc4[t] < band[t][0]]
out["n_above_band"] = len(above); out["n_below_band"] = len(below)
outside = sum(sum(d[t] > band[t][1] or d[t] < band[t][0] for t in teams) for d in draws[:2000]) / 2000
out["outside_by_chance"] = round(outside, 1)
out["pit_schools"] = sum(1 for s in SCHOOLS if any(s in colleges(r) for r in G4 if r["team"] == "PIT"))

# Careers, drafted 2000-2020
def wilson(x, n, z=1.96):
    p = x / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (c - h)), round(100 * (c + h))
picks = [r for r in csv.DictReader(open(D / "draft_picks.csv")) if 2000 <= int(r["season"]) <= 2020]
def yrs(r): return int(r["to"]) - int(r["season"]) + 1 if r["to"] else 0
def career(G, k):
    n = len(G)
    five = sum(yrs(r) >= 5 for r in G); pb = sum(int(r["probowls"] or 0) > 0 for r in G)
    never = sum((r["games"] or "0") in ("", "0") for r in G)
    out[f"{k}_drafted"] = n
    out[f"{k}_five"] = round(100 * five / n); out[f"{k}_five_lo"], out[f"{k}_five_hi"] = wilson(five, n)
    out[f"{k}_pb"] = round(100 * pb / n); out[f"{k}_pb_lo"], out[f"{k}_pb_hi"] = wilson(pb, n)
    out[f"{k}_never"] = round(100 * never / n); out[f"{k}_never_n"] = never
    out[f"{k}_never_lo"], out[f"{k}_never_hi"] = wilson(never, n)
career(picks, "all")
for s, k in SCHOOLS.items():
    career([r for r in picks if r["college"] == DRAFT_NAME[s]], k)
out["vt_never_exp"] = round(out["vt_drafted"] * out["all_never"] / 100)
d26 = [r for r in csv.DictReader(open(D / "draft_picks.csv")) if r["season"] == "2026"]
for s, k in SCHOOLS.items():
    out[f"{k}_d26"] = sum(r["college"] == DRAFT_NAME[s] for r in d26)

if "--figure" in sys.argv:
    rows = sorted(teams, key=lambda t: (-tc4[t], t))
    print(json.dumps([[t, tc4[t], round(size[t] * share, 1), *band[t]] for t in rows]))
else:
    print(json.dumps(out))
