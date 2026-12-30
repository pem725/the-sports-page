#!/usr/bin/env python3
"""Receipt for queue/243-ballpark-novelty.html.

Reads research/stadium-novelty/novelty.json, written by research/stadium-novelty/novelty.py
from the Lahman tables (HomeGames, Parks, Teams). The Lahman export lives in
~/.cache/sports-page/stadium/; when it is present this receipt reruns the analysis first,
otherwise it reads the committed aggregates.

  * A "new park" = a franchise's main park changes to one first used that year or the year
    before, opened 1989-2023, and kept the next season. 23 parks.
  * Crowd = attendance per opening. 2020 and 2021 are left out (no or few fans).
  * Counts compare each season at the new park with the last season at the old one.
  * The curve holds fixed each season's league-wide level, each franchise's usual level and
    its winning this year and last; 95% ranges from a franchise bootstrap (300 draws).
  * Kansas City: 2.1 million projected over 81 games against the 2025 average of 21,590
    (MLB Stats API: 1,748,801 / 81).

Prints one JSON object. `--figure` prints the curve.
"""
import json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
if (pathlib.Path.home() / ".cache/sports-page/stadium/HomeGames.csv").exists():
    subprocess.run([sys.executable, str(ROOT / "research/stadium-novelty/novelty.py")],
                   check=True, stdout=subprocess.DEVNULL)
d = json.load(open(ROOT / "research/stadium-novelty/novelty.json"))
if "--figure" in sys.argv:
    print(json.dumps(d["curve"])); sys.exit()
c = {x["k"]: x for x in d["curve"]}; n = {x["k"]: x for x in d["counts"]}
r = lambda v: int(round(v))
kc_game = 2_100_000 / 81
out = dict(
    n_parks=d["n_parks"], first_year=min(p[1] for p in d["parks"]), last_year=max(p[1] for p in d["parks"]),
    y0_n=n[0]["n"], y0_up20=n[0]["up20"], y10_n=n[10]["n"], y10_up20=n[10]["up20"], y10_up0=n[10]["up0"],
    y12_n=n[12]["n"],
    adj_y0=r(c[0]["pct"]), adj_y0_lo=r(c[0]["lo"]), adj_y0_hi=r(c[0]["hi"]),
    adj_y1=r(c[1]["pct"]), adj_y3=r(c[3]["pct"]), adj_y5=r(c[5]["pct"]),
    adj_y10=r(c[10]["pct"]), adj_y10_lo=round(c[10]["lo"], 1), adj_y10_hi=r(c[10]["hi"]),
    raw_y0=r(next(x["pct"] for x in d["raw"] if x["k"] == 0)),
    kc_old=21590, kc_new=r(kc_game), kc_pct=r(100 * (kc_game / 21590 - 1)),
)
print(json.dumps(out))
