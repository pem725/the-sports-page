#!/usr/bin/env python3
"""Receipt for What Repeats, Part 1: hitters (queue/216-what-repeats-hitters.html). See _baseball_repeats.py."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _baseball_repeats import flat, repeat_rates, season  # noqa: E402

rr = repeat_rates()
out = flat(rr, "hitters", "")
c = rr["context"]
out["hitter_seasons"] = c["hitter_seasons"]; out["league_hits_per100_2015"] = 100 * c["hit_avg_2015"]
h = {y: season(547180, "hitting", y) for y in (2015, 2016)}          # Bryce Harper
for y, s in h.items():
    out[f"harper_hits_per100_{y}"] = 100 * float(s["avg"])
    out[f"harper_so_per100_{y}"] = 100 * s["strikeOuts"] / s["plateAppearances"]
    out[f"harper_pa_{y}"] = s["plateAppearances"]
out["harper_above_avg"] = out["harper_hits_per100_2015"] - out["league_hits_per100_2015"]
out["harper_2016_guess"] = out["league_hits_per100_2015"] + out["avg_r"] * out["harper_above_avg"]
print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
