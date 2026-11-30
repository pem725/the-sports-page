#!/usr/bin/env python3
"""Receipt for What Repeats, Part 4: pass rushers (queue/219-what-repeats-pass-rush.html).

Recomputes from research/constructs/football/data/dl.csv (built by 15_build_dl.py
from nflverse play-by-play, snap counts and PFR charting). dl.csv holds rates per 100 snaps; counts are rate x snaps / 100.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import estimators as est  # noqa: E402
from _pairs import pairs, rows  # noqa: E402

dl = [r for r in rows("data/dl.csv") if int(r["year"]) <= 2025]
f = lambda r, v: float(r[v]) if r[v] not in ("", "nan", "NA") else np.nan
rate = lambda r, v: f(r, v)                    # dl.csv already holds rates per 100 snaps
count = lambda r, v: f(r, v) * f(r, "snaps") / 100
share = lambda r: f(r, "sacks") / f(r, "prss") if f(r, "prss") > 0 else np.nan
P = pairs(dl)
out = {"player_seasons": len(dl), "pairs": len(P)}
for name, g in (("press", lambda r: rate(r, "prss")), ("sack", lambda r: rate(r, "sacks")),
                ("finish", share), ("tk_run", lambda r: rate(r, "tk_run")), ("tfl_run", lambda r: rate(r, "tfl_run"))):
    r = est.repeat_rate([g(a) for a, _ in P], [g(b) for _, b in P])
    out[f"{name}_r"], out[f"{name}_lo"], out[f"{name}_hi"], out[f"{name}_n"] = r["r"], r["lo"], r["hi"], r["n"]

# Which predicts next season's sacks better: this season's pressures or its sacks?
x_p = np.array([rate(a, "prss") for a, _ in P]); x_s = np.array([rate(a, "sacks") for a, _ in P])
y_s = np.array([rate(b, "sacks") for _, b in P])
ok = ~(np.isnan(x_p) | np.isnan(x_s) | np.isnan(y_s)); x_p, x_s, y_s = x_p[ok], x_s[ok], y_s[ok]
out["press_to_sack"] = np.corrcoef(x_p, y_s)[0, 1]; out["sack_to_sack"] = np.corrcoef(x_s, y_s)[0, 1]
out["diff"] = out["press_to_sack"] - out["sack_to_sack"]
rng = np.random.default_rng(8); n = len(y_s); d = []
for _ in range(2000):
    i = rng.integers(0, n, n)
    d.append(np.corrcoef(x_p[i], y_s[i])[0, 1] - np.corrcoef(x_s[i], y_s[i])[0, 1])
out["diff_lo"], out["diff_hi"] = np.quantile(d, [0.025, 0.975])

sk = np.nansum([count(r, "sacks") for r in dl]); pr = np.nansum([count(r, "prss") for r in dl])
out["sacks_per_pressure_in4"] = 4 * sk / pr
g = [r for r in dl if r["name"] == "Myles Garrett" and r["year"] == "2025"][0]
out["garrett_sacks"] = count(g, "sacks"); out["garrett_press"] = count(g, "prss")
out["garrett_finish_in10"] = 10 * f(g, "sacks") / f(g, "prss")
for grp in sorted({r["grp"] for r in dl}):
    G = [r for r in dl if r["grp"] == grp]
    # tfl_all is every official TFL credit; tfl_run is the ones on non-sack plays (15_build_dl.py)
    a = np.nansum([count(r, "tfl_all") for r in G]); b = np.nansum([count(r, "tfl_run") for r in G])
    out[f"sack_share_of_tfl_{grp}"] = 100 * (a - b) / a
print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
