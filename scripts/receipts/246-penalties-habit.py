#!/usr/bin/env python3
"""Receipt for 246-penalties-habit: prints one JSON object.

nflverse play-by-play and CFBD box scores stay in ~/.cache (never committed).
Where both exist this RE-RUNS research/penalties/analyze.py; elsewhere it reads
research/penalties/results.json, the aggregates that script writes and git keeps.
The yards-per-play comparison is read from research/split-half/results.json.
"""
import json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
P = R / "research" / "penalties"
H = pathlib.Path.home() / ".cache/sports-page"
if (H / "nflverse/pbp/play_by_play_2025.csv.gz").exists() and (H / "cfbd/gt").exists():
    subprocess.run([sys.executable, str(P / "analyze.py")], check=True, stdout=subprocess.DEVNULL)
d = json.load(open(P / "results.json"))
sh = json.load(open(R / "research/split-half/results.json"))["stats"]["net_ypp"]
p = lambda v: round(100 * v)
o = dict(nfl_first=d["nfl_seasons"][0], nfl_last=d["nfl_seasons"][1], cfb_first=d["cfb_seasons"][0], cfb_last=d["cfb_seasons"][-1])
for lg in ("nfl", "cfb"):
    x = d[lg]
    o.update({f"{lg}_n": x["n"], f"{lg}_pen": round(x["pen_per_game"]),
              f"{lg}_stay": p(x["stay"]), f"{lg}_stay_lo": p(x["stay_lo"]), f"{lg}_stay_hi": p(x["stay_hi"]),
              f"{lg}_most": round(x["most_pen_margin"], 1), f"{lg}_most_lo": round(x["most_pen_margin_lo"], 1), f"{lg}_most_hi": round(x["most_pen_margin_hi"], 1),
              f"{lg}_least": round(x["least_pen_margin"], 1), f"{lg}_least_lo": round(x["least_pen_margin_lo"], 1), f"{lg}_least_hi": round(x["least_pen_margin_hi"], 1),
              f"{lg}_most_abs": abs(round(x["most_pen_margin"], 1)),
              f"{lg}_gap_lo": round(x["margin_gap_lo"], 1), f"{lg}_gap_hi": round(x["margin_gap_hi"], 1)})
c = d["nfl_coach"]
o.update(same_n=c["same"]["n"], same_r=round(c["same"]["r"], 2), same_lo=round(c["same"]["lo"], 2), same_hi=round(c["same"]["hi"], 2),
         new_n=c["new"]["n"], new_r=round(c["new"]["r"], 2), new_lo=round(c["new"]["lo"], 2), new_hi=round(c["new"]["hi"], 2),
         same_top=round(c["same"]["top_n"]), same_stayed=round(c["same"]["stayed"]), same_stay=p(c["same"]["stay"]), same_stay_lo=p(c["same"]["stay_lo"]), same_stay_hi=p(c["same"]["stay_hi"]),
         new_top=round(c["new"]["top_n"]), new_stayed=round(c["new"]["stayed"]), new_stay=p(c["new"]["stay"]), new_stay_lo=p(c["new"]["stay_lo"]), new_stay_hi=p(c["new"]["stay_hi"]),
         ypp_top=round(sh["other_margin_top"], 1), ypp_bot=round(-sh["other_margin_bot"], 1))
print(json.dumps(o))
