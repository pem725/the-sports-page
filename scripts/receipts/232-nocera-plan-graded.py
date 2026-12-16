"""Receipt for Issue 232: grading Joe Nocera's 2011 plan to pay college athletes.
Reads data/ncaa/nocera-2011-plan.json and prints every number the piece prints."""
import json, pathlib
d = json.loads((pathlib.Path(__file__).resolve().parents[2] / "data/ncaa/nocera-2011-plan.json").read_text())
p = d["plan"]
cap_2011 = p["football_cap"] + p["basketball_cap"]
infl = d["cpi_u_annual"]["2025"] / d["cpi_u_annual"]["2011"]
cap_real = cap_2011 * infl
top = sum(d["power4_2026"].values()) + len(d["power_independents_2026"])
fbs_now = sum(d["fbs_2026_by_conference"].values())
print(json.dumps({
    "cap_2011_m": round(cap_2011 / 1e6, 2),
    "cap_real_m": round(cap_real / 1e6, 1),
    "settlement_m": round(d["settlement_cap_2025"] / 1e6, 1),
    "cap_ratio": round(d["settlement_cap_2025"] / cap_real, 1),
    "min_floor_m": round((p["football_roster"] + p["basketball_roster"]) * p["min_salary"] / 1e6, 3),
    "predicted_top": p["predicted_top_schools"],
    "top_now": top,
    "fbs_then": p["fbs_at_time"],
    "fbs_now": fbs_now,
    "fbs_growth": fbs_now - p["fbs_at_time"],
}))
