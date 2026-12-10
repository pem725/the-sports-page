#!/usr/bin/env python3
"""Receipt for queue/230-bowl-motivation.html (does motivation decide bowl games?).

Re-runs research/bowls/motivation.py on committed data only (data/bowls/*.json,
data/cfb-postseason-games.json, data/cfb-regular-games.json,
data/cfb-preseason-final-polls.json) and prints one JSON object of every printed
estimate. The analysis seeds its bootstrap, so intervals reproduce exactly.
"""
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
r = json.loads(subprocess.run([sys.executable, str(REPO / "research/bowls/motivation.py"), "--json"],
                              capture_output=True, text=True, check=True).stdout)
t1, t2, t3, t4, fig = r["T1"], r["T2"], r["T3"], r["T4"], r["fig"]
out = {
    "n_bowls": r["n_bowls"],
    "n_reg": r["n_reg"],
    "dog_reg": 100 * fig["dog_reg"][0],
    "dog_bowl": 100 * fig["dog_bowl"][0],
    "dog_bowl_lo": 100 * fig["dog_bowl"][1][0],
    "dog_bowl_hi": 100 * fig["dog_bowl"][1][1],
    "dog_bowl_exp": 100 * fig["dog_bowl_expected"],
    "sd_reg": t1["sd_reg"],
    "sd_bowl": t1["sd_bowl"],
    "fallen_n": t2["n"],
    "fallen_won": t2["won"],
    "fallen_exp": t2["expected_wins"],
    "fallen_miss": t2["mean_miss"],
    "fallen_lo": t2["ci"][0],
    "fallen_hi": t2["ci"][1],
    "fav_bowl_miss": t3["fav_bowl"],
    "fav_lo": t3["fav_bowl_ci"][0],
    "fav_hi": t3["fav_bowl_ci"][1],
    "move_bowl": t4["bowl"]["mean_move"],
    "move_reg": t4["reg"]["mean_move"],
    "move_bowl_lo": fig["move_bowl"][1][0],
    "move_bowl_hi": fig["move_bowl"][1][1],
    "moved3_bowl": 100 * t4["bowl"]["moved_3plus"],
    "moved3_reg": 100 * t4["reg"]["moved_3plus"],
    "n_open_bowl": t4["bowl"]["n"],
    "gain_bowl": t4["bowl"]["gain"],
    "gain_reg": t4["reg"]["gain"],
}
print(json.dumps(out))
