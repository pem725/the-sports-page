#!/usr/bin/env python3
"""Receipt for 250-coach-three-seasons: prints one JSON object.

The nflverse games file stays in ~/.cache. Where it exists this RE-RUNS
research/coach-knowable/analyze.py for both samples (100+ games, and 68+ games);
elsewhere it reads the committed results files. Shares within one win a season get
Wilson 95% ranges (counts of coaches)."""
import json, math, os, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[2]
P = R / "research" / "coach-knowable"
if (pathlib.Path.home() / ".cache/sports-page/nflverse/games.csv").exists():
    subprocess.run([sys.executable, str(P / "analyze.py")], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(P / "analyze.py")], check=True, stdout=subprocess.DEVNULL,
                   env=dict(os.environ, CK_MIN="68", CK_OUT="results_min68.json"))
a = json.load(open(P / "results.json")); b = json.load(open(P / "results_min68.json"))
n = a["n_coaches"]
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (c - h)), round(100 * (c + h))
o = dict(n=n, first_year=a["seasons"][0] + 1, last_year=a["seasons"][1], median_games=round(a["median_career_games"]),
         settle=a["settle_half"], n68=b["n_coaches"])
for g, v in a["convergence"].items():
    k = round(v[2] * n); lo, hi = wilson(k, n)
    o.update({f"k{g}": k, f"p{g}": round(100 * v[2]), f"p{g}_lo": lo, f"p{g}_hi": hi})
f17 = a["forecast"]["17"]
o.update(naive17=round(f17["naive_w"], 1), flat17=round(f17["flat_w"], 1), best17=round(f17["miss_w"], 1),
         r17=round(f17["r"], 2), r17_lo=round(f17["lo"], 2), r17_hi=round(f17["hi"], 2))
w = b["forecast"]
o.update(w_r17=round(w["17"]["r"], 2), w_r51=round(w["51"]["r"], 2), w_r51_lo=round(w["51"]["lo"], 2), w_r51_hi=round(w["51"]["hi"], 2),
         w_naive51=round(w["51"]["naive_w"], 1), w_flat51=round(w["51"]["flat_w"], 1), w_best51=round(w["51"]["miss_w"], 1))
print(json.dumps(o))
