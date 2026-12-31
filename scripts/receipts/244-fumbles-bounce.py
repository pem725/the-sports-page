#!/usr/bin/env python3
"""Receipt for 244-fumbles-bounce: prints one JSON object.

The nflverse play-by-play stays in ~/.cache (never committed). Where it exists,
this RE-RUNS research/split-half/analyze.py first; everywhere else (the publish
run) it reads research/split-half/results.json, the aggregates that script
writes and git keeps.
"""
import json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
SH = R / "research" / "split-half"
if (pathlib.Path.home() / ".cache/sports-page/nflverse/pbp/play_by_play_2025.csv.gz").exists():
    subprocess.run([sys.executable, str(SH / "analyze.py")], check=True, stdout=subprocess.DEVNULL)
d = json.load(open(SH / "results.json"))
s, ls = d["stats"], d["lost_share"]
p = lambda v: round(100 * v)
out = dict(n=d["n_team_seasons"], first_year=d["first_season"], last_year=d["last_season"],
           total_fumbles=ls["total_fumbles"], total_lost=ls["total_lost"], lost_per100=p(ls["overall"]),
           unlucky_this=p(ls["unlucky_this"]), unlucky_other=p(ls["unlucky_other"]),
           lucky_this=p(ls["lucky_this"]), lucky_other=p(ls["lucky_other"]),
           per_half=round(ls["fumbles_per_half"]),
           ypp_top_margin=round(s["net_ypp"]["other_margin_top"], 1),
           ypp_bot_margin=round(-s["net_ypp"]["other_margin_bot"], 1),
           fl_top_margin=round(-s["fum_lost"]["other_margin_top"], 1),
           fl_bot_margin=round(s["fum_lost"]["other_margin_bot"], 1))
for k, name in (("margin", "margin"), ("net_ypp", "ypp"), ("penalties", "pen"), ("ints", "int"),
                ("fumbles", "fum"), ("fum_lost", "fl"), ("lost_share", "share")):
    out[f"{name}_stay"], out[f"{name}_lo"], out[f"{name}_hi"] = p(s[k]["topq_stay"]), p(s[k]["topq_lo"]), p(s[k]["topq_hi"])
# penalties: one number, one source -- the dedicated analysis behind 246 (same data, same test)
pn = json.load(open(R / "research" / "penalties" / "results.json"))["nfl"]
out["pen_stay"], out["pen_lo"], out["pen_hi"] = p(pn["stay"]), p(pn["stay_lo"]), p(pn["stay_hi"])
if "--figure" in sys.argv:
    print(json.dumps(out, indent=1))
else:
    print(json.dumps(out))
