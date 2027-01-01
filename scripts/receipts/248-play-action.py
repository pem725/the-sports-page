#!/usr/bin/env python3
"""Receipt for 248-play-action: prints one JSON object.

nflverse play-by-play and FTN charting stay in ~/.cache (never committed). Where
both exist this RE-RUNS research/run-sets-up-pass/analyze.py; elsewhere it reads
research/run-sets-up-pass/results.json, the aggregates that script writes.
"""
import json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
P = R / "research" / "run-sets-up-pass"
C = pathlib.Path.home() / ".cache/sports-page/nflverse"
if (C / "pbp/play_by_play_2025.csv.gz").exists() and (C / "ftn/ftn_charting_2025.csv").exists():
    subprocess.run([sys.executable, str(P / "analyze.py")], check=True, stdout=subprocess.DEVNULL)
d = json.load(open(P / "results.json"))
t1, t2 = d["test1"], d["test2"]
ch = t1["chunk"]
o = dict(n_split=t1["n"], runs=ch["runs"], runs20=ch["runs20"], dbs=ch["dbs"], dbs20=ch["dbs20"],
         run_1in=round(ch["runs"] / ch["runs20"]), db_1in=round(ch["dbs"] / ch["dbs20"]),
         n_seasons=t2["n_team_seasons"], pa_yds=round(t2["pa_yds"], 1), npa_yds=round(t2["npa_yds"], 1),
         pa_share=round(100 * t2["pa_share"]), n_games=t2["n_games"])
for k in ("all", "top", "mid", "bottom"):
    v = t2[f"yds_{k}"]
    o.update({f"b_{k}": round(v[0], 1), f"b_{k}_lo": round(v[1], 1), f"b_{k}_hi": round(v[2], 1), f"b_{k}_n": v[3]})
if "--figure" in sys.argv:
    print(json.dumps(o, indent=1))
else:
    print(json.dumps(o))
