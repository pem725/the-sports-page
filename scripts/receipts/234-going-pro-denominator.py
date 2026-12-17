"""Receipt for Issue 234: the same draft picks, five denominators.
Reads data/ncaa/going-pro-2026.json (the NCAA's own counts) and prints every number the piece prints."""
import json, math, pathlib
d = json.loads((pathlib.Path(__file__).resolve().parents[2] / "data/ncaa/going-pro-2026.json").read_text())
b, f = d["mbb"], d["football"]
one_in = lambda num, den: round(den / num)
yrs = d["mbb_d1_by_draft"]
rates = [y["drafted"] / y["d1_eligible"] for y in yrs]
print(json.dumps({
    "mbb_drafted": b["ncaa_drafted"],
    "mbb_all_players": b["ncaa_participants"],
    "mbb_one_in_roster": one_in(b["ncaa_drafted"], b["ncaa_participants"]),
    "mbb_one_in_ncaa": one_in(b["ncaa_drafted"], b["ncaa_draft_eligible"]),
    "mbb_one_in_d1": one_in(b["ncaa_drafted"], b["d1_draft_eligible"]),
    "mbb_one_in_p4": one_in(b["p4_drafted"], b["p4_draft_eligible"]),
    "mbb_d1_paid_pct": round(100 * (b["ncaa_drafted"] + b["d1_other_pro"]) / b["d1_draft_eligible"]),
    "mbb_d1_paid_n": b["ncaa_drafted"] + b["d1_other_pro"],
    "mbb_d1_class": b["d1_draft_eligible"],
    "mbb_ncaa_class": b["ncaa_draft_eligible"],
    "mbb_p4_class": b["p4_draft_eligible"],
    "mbb_p4_drafted": b["p4_drafted"],
    "fb_drafted": f["ncaa_drafted"],
    "fb_one_in_ncaa": one_in(f["ncaa_drafted"], f["ncaa_draft_eligible"]),
    "fb_one_in_d1": one_in(f["ncaa_drafted"], f["d1_draft_eligible"]),
    "fb_one_in_fbs": one_in(f["fbs_drafted"], f["fbs_draft_eligible"]),
    "fb_one_in_p4": one_in(f["p4_drafted"], f["p4_draft_eligible"]),
    "fb_one_in_fcs": one_in(f["fcs_drafted"], f["fcs_draft_eligible"]),
    "fb_fcs_drafted": f["fcs_drafted"],
    "d1_years": len(yrs),
    "d1_best_one_in": round(1 / max(rates)),
    "d1_worst_one_in": round(1 / min(rates)),
    "d1_pooled_one_in": round(sum(y["d1_eligible"] for y in yrs) / sum(y["drafted"] for y in yrs)),
}))
