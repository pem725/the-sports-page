#!/usr/bin/env python3
"""Receipt for 245-kentucky-fade: re-runs research/close-wins/analyze.py (committed
data only, no API calls) and prints one JSON object."""
import json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
subprocess.run([sys.executable, str(R / "research/close-wins/analyze.py")], check=True, stdout=subprocess.DEVNULL)
subprocess.run([sys.executable, str(R / "research/close-wins/sensitivity.py")], check=True, stdout=subprocess.DEVNULL)
d = json.load(open(R / "research/close-wins/results.json"))
sv = json.load(open(R / "research/close-wins/sensitivity.json"))
o = dict(n=d["n_team_seasons"], first_year=d["first_season"], last_year=d["last_season"])
for g in ("lucky", "unlucky", "everyone"):
    for k in ("n", "first_per100", "first_lo", "first_hi", "later_per100", "later_lo", "later_hi", "scoring_said_per100"):
        v = d[g][k]
        o[f"{g}_{k}"] = v if k == "n" else round(v)
o["luck_r"] = round(d["luck_repeat_r"], 2)
c = d["close_perfect"]
o.update(close_n=c["n"], close_w=c["later_close_wins"], close_g=c["later_close_games"], close_per100=round(c["later_per100"]))
k = d["kentucky"]
o.update(ky_w1=int(k["w1"]), ky_l1=int(k["l1"]), ky_x1=round(k["x1"]), ky_w2=int(k["w2"]), ky_l2=int(k["l2"]),
         ky_x2=round(k["x2"]), ky_onept=k["one_point_wins"], ky_ypp1=k["ypp_first"], ky_ypp2=abs(k["ypp_later"]))
o.update(sens_n=sv["n_versions"], sens_min=round(sv["later_min"]), sens_max=round(sv["later_max"]))
print(json.dumps(o))
