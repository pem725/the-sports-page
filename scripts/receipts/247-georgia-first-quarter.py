#!/usr/bin/env python3
"""Receipt for 247-georgia-first-quarter: re-runs research/georgia-quarters/analyze.py
on the committed games.json (no API) and prints one JSON object."""
import json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
G = R / "research" / "georgia-quarters"
subprocess.run([sys.executable, str(G / "analyze.py")], check=True, stdout=subprocess.DEVNULL)
d = json.load(open(G / "results.json"))
s = d["seasons"]
q1s = {y: v["q1"] for y, v in s.items() if y != "2026"}
o = dict(first_year=d["first"], last_year=d["last"], n_seasons=d["n_seasons"], q1_best=d["seasons_q1_best"],
         q1_beats_q2=d["ga_q1_beats_q2"],
         strong_n=d["strong"]["n"], strong_q1=d["strong"]["q1_best"], strong_q2=d["strong"]["q2_best"],
         strong_expect=round(d["n_seasons"] * d["strong"]["q1_best"] / d["strong"]["n"]),
         y26_q1=round(s["2026"]["q1"], 1), y26_q2=round(s["2026"]["q2"], 1), y26_rank=s["2026"]["q1_rank"], y26_teams=s["2026"]["n_teams"],
         y26_games=s["2026"]["games"],
         best_rank_before=min(v["q1_rank"] for y, v in s.items() if y != "2026"),
         worst_rank_before=max(v["q1_rank"] for y, v in s.items() if y != "2026"),
         y24_q1=abs(round(s["2024"]["q1"], 1)), y24_rank=s["2024"]["q1_rank"], y24_rest=round(s["2024"]["rest"], 1),
         y23_q1=round(s["2023"]["q1"], 1), y23_rest=round(s["2023"]["rest"], 1),
         y25_q1=round(s["2025"]["q1"], 1), y25_rest=round(s["2025"]["rest"], 1),
         au_ga=d["auburn"]["ga_pts"], au_au=d["auburn"]["au_pts"], au_q1_ga=d["auburn"]["ga"][0], au_q1_au=d["auburn"]["au"][0],
         au_mid_au=d["auburn"]["au"][1] + d["auburn"]["au"][2])
if "--figure" in sys.argv:
    print(json.dumps(s))
else:
    print(json.dumps(o))
