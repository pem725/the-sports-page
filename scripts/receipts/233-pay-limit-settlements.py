"""Receipt for Issue 233: what the NCAA's pay limits cost it in court.
Reads data/ncaa/pay-limit-settlements.json and prints every number the piece prints."""
import json, pathlib
d = json.loads((pathlib.Path(__file__).resolve().parents[2] / "data/ncaa/pay-limit-settlements.json").read_text())
c = {x["case"]: x for x in d["cases"]}
coach = [x for x in d["cases"] if x["who"] == "coaches"]
law, ray = c["Law v. NCAA"], c["Ray v. NCAA"]
print(json.dumps({
    "n_coaches": sum(x["class_size"] for x in coach),
    "coach_paid_m": round(sum(x["paid"] for x in coach) / 1e6),
    "all_paid_b": round(sum(x["paid"] for x in d["cases"]) / 1e9, 1),
    "house_b": round(c["House v. NCAA"]["paid"] / 1e9, 1),
    "law_actual_m": round(law["jury_actual_damages"] / 1e6, 1),
    "law_trebled_m": round(law["jury_trebled"] / 1e6),
    "law_paid_m": law["paid"] / 1e6,
    "law_per_coach": round(law["paid"] / law["class_size"], -3),
    "law_paid_over_actual": round(law["paid"] / law["jury_actual_damages"], 1),
    "ray_per_coach": round(ray["paid"] / ray["class_size"], -3),
    "smart_per_coach": round(c["Smart v. NCAA"]["paid"] / c["Smart v. NCAA"]["class_size"], -3),
    "ray_years": 2023 - 1992,
}))
