#!/usr/bin/env python3
"""Receipt for 239-nfl-playoff-predictors: what picks NFL playoff winners.

Re-runs research/playoff-predictors/1_analyze.py (2002-2025, held out by season,
from the committed teams.csv / playoffs.csv that 0_extract.py writes from nflverse)
and 2_field.py (the 2026 field through Week 16, from data/nfl-odds.json).
Prints one JSON object in the units the text uses (63 for "63 of every 100").
"""
import importlib.util, json, pathlib, subprocess, sys
from math import exp

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
R = REPO / "research" / "playoff-predictors"
a = json.loads(subprocess.run([sys.executable, str(R / "1_analyze.py")], capture_output=True,
                              text=True, check=True).stdout)
spec = importlib.util.spec_from_file_location("field", R / "2_field.py")
fm = importlib.util.module_from_spec(spec); spec.loader.exec_module(fm)
A, B = fm.coefs()
F = {r["team"]: r for r in fm.field()}
P = lambda home, gap: 100 / (1 + exp(-(A * home + B * gap)))

out = {"games": a["games"], "crowd_games": a["crowd_games"], "crowd_right": a["crowd"]["right"],
       "margin_right": a["margin"]["right"]}
for k, name in [("margin", "margin"), ("crowd", "crowd"), ("record", "record"), ("home", "home"),
                ("late_margin", "late"), ("close_wpct", "close"), ("to_net", "to"),
                ("succ_net", "succ"), ("epa_net", "epa")]:
    out[f"{name}_rate"] = 100 * a[k]["rate"]
    out[f"{name}_lo"], out[f"{name}_hi"] = (100 * v for v in a[k]["ci"])
out["ceiling"] = 100 * a["ceiling"]["expected_right_rate"]
out["fav_under60"] = 100 * a["ceiling"]["share_games_fav_under_60"]
out["fav_over75"] = 100 * a["ceiling"]["share_games_fav_over_75"]
out["late_combo_rate"] = 100 * a["margin+late_margin"]["rate"]
out["late_combo_loss"] = -100 * a["margin+late_margin"]["vs_margin"]
out["close_combo_gain"] = 100 * a["margin+close_wpct"]["vs_margin"]
out["to_combo_gain"] = 100 * a["margin+to_net"]["vs_margin"]
out["home_equal"] = P(1, 0)
out["home_gap6"] = P(1, 6)
out["pts_per_point"] = P(0, 1) - 50
# the 2026 field, through Week 16
out["sf_ppg"] = F["SF"]["ppg"]
out["den_wins"] = int(F["DEN"]["record"].split("-")[0])
out["den_ppg"] = F["DEN"]["ppg"]
out["kc_ppg"] = F["KC"]["ppg"]
out["den_home_vs_kc"] = P(1, F["DEN"]["ppg"] - F["KC"]["ppg"])
out["sea_last4"] = F["SEA"]["last4"]
out["nyg_ppg"] = F["NYG"]["ppg"]
out["field_n"] = len(F)
print(json.dumps(out))
