#!/usr/bin/env python3
"""Receipt for What Repeats, Part 3: pitchers (queue/218-what-repeats-pitchers.html). See _baseball_repeats.py."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _baseball_repeats import flat, repeat_rates, season  # noqa: E402

rr = repeat_rates()
out = {**flat(rr, "SP", "sp_"), **flat(rr, "RP", "rp_")}
c = rr["context"]
out.update(sp_seasons=c["sp_seasons"], rp_seasons=c["rp_seasons"], sp_era_2021=c["sp_era_2021"],
           sp_era_2022=c["sp_era_2022"], sp_ip_full=c["sp_ip_full"], rp_ip_full=c["rp_ip_full"])
for y in (2021, 2022):                                                # Dylan Cease
    s = season(656302, "pitching", y)
    out[f"cease_so_{y}"] = s["strikeOuts"]; out[f"cease_era_{y}"] = float(s["era"])
out["cease_better_2021"] = out["sp_era_2021"] - out["cease_era_2021"]
print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
