#!/usr/bin/env python3
"""Receipt for 249-coach-shelf-life: prints one JSON object.

The nflverse games file stays in ~/.cache (never committed). Where it exists this
RE-RUNS research/coach-shelf-life/analyze.py; elsewhere it reads results.json.
Win shares are turned into wins per 17 games, the current NFL season.
"""
import json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
P = R / "research" / "coach-shelf-life"
if (pathlib.Path.home() / ".cache/sports-page/nflverse/games.csv").exists():
    subprocess.run([sys.executable, str(P / "analyze.py")], check=True, stdout=subprocess.DEVNULL)
d = json.load(open(P / "results.json"))
e, g, s, f, b = d["ends"], d["gain_compare"], d["second_job"], d["first_time"], d["belichick_split"]
w17 = lambda x: round(17 * x, 1)
o = dict(first_year=d["seasons"][0], last_year=d["seasons"][1], coach_seasons=d["coach_seasons"],
         ends_n=e["n"], ends_below=e["last_below_earlier_best"], ends_after_peak=round(e["median_after_peak"]),
         ends_peak_last=e["peak_in_last"], peak_w=w17(e["mean_peak"]), last_w=w17(e["mean_last"]),
         n_second=s["n"], n_first=f["n"], prior_w=w17(s["mean_prior"]),
         g_second=w17(g["second"]), g_second_lo=w17(g["second_ci"][0]), g_second_hi=w17(g["second_ci"][1]),
         g_first=w17(g["first"]), g_first_lo=w17(g["first_ci"][0]), g_first_hi=w17(g["first_ci"][1]),
         g_diff_lo=w17(g["lo"]), g_diff_hi=w17(g["hi"]),
         proven_n=s["proven"]["n"], proven_improved=s["proven"]["improved"], proven_matched=s["proven"]["matched_old"],
         bb_w=int(b["with_brady"]["wins"]), bb_g=b["with_brady"]["games"], bb_l=int(b["with_brady"]["games"] - b["with_brady"]["wins"]),
         bb_seasons=b["with_brady"]["seasons"], bb_pct=round(100 * b["with_brady"]["wp"]),
         bb_lo=round(100 * b["with_ci"][0]), bb_hi=round(100 * b["with_ci"][1]),
         nb_w=int(b["without_brady"]["wins"]), nb_l=int(b["without_brady"]["games"] - b["without_brady"]["wins"]),
         nb_seasons=b["without_brady"]["seasons"], nb_pct=round(100 * b["without_brady"]["wp"]),
         nb_lo=round(100 * b["without_ci"][0]), nb_hi=round(100 * b["without_ci"][1]))
print(json.dumps(o))
