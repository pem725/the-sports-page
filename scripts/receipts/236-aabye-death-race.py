#!/usr/bin/env python3
"""Receipt for 236-aabye-death-race: every number in the piece, from data/deathrace/death-race.json
(built by research/deathrace/build.py from the organizer's results files, cross-checked against DUV).
Prints one JSON object for scripts/check_receipts.py."""
import json, math, pathlib

D = json.loads((pathlib.Path(__file__).resolve().parents[2] / "data/deathrace/death-race.json").read_text())
Y = {r["year"]: r for r in D["years"]}
R = D["repeat_2007_2017"]
fin_years = [y for y in range(2003, 2010)]
out = {}
out["finishes"] = sum(1 for y in fin_years if Y[y]["aabye"]["rank"])                     # 7
out["age_first"], out["age_last_finish"] = Y[2003]["age"], Y[2009]["age"]               # 62, 68
st = sum(Y[y]["starters"] for y in fin_years); fn = sum(Y[y]["finishers"] for y in fin_years)
out["field_rate_0309"] = 100 * fn / st                                                  # about 44
naive = math.prod(Y[y]["finishers"] / Y[y]["starters"] for y in fin_years)
out["naive_one_in"] = 1 / naive                                                         # about 270
p_rep = R["finished_then_finished"] / (R["finished_then_finished"] + R["finished_then_not"])
p_dnf = R["dnf_then_finished"] / (R["dnf_then_finished"] + R["dnf_then_not"])
out["rep_n"] = R["finished_then_finished"] + R["finished_then_not"]                    # 155
out["rep_fin"] = R["finished_then_finished"]                                            # 96
out["rep_pct"] = 100 * p_rep                                                            # 62
out["dnf_n"] = R["dnf_then_finished"] + R["dnf_then_not"]                              # 334
out["dnf_fin"] = R["dnf_then_finished"]                                                 # 84
out["dnf_pct"] = 100 * p_dnf                                                            # 25
allst = sum(Y[y]["starters"] for y in range(2007, 2018)); allfn = sum(Y[y]["finishers"] for y in range(2007, 2018))
out["all_starts"], out["all_pct"] = allst, 100 * allfn / allst                          # 3,455; 36
habit = (Y[2003]["finishers"] / Y[2003]["starters"]) * p_rep ** 6
out["habit_one_in"] = 1 / habit                                                         # about 30
out["first_fin_2003"] = Y[2003]["finishers"]                                           # 62
out["age_group_wins"] = sum(1 for y in fin_years if Y[y]["aabye"]["age_rank"] == 1)    # 6
out["first_rank"], out["first_starters"] = Y[2003]["aabye"]["rank"], Y[2003]["starters"]  # 21st of 106
out["ahead_2003"] = Y[2003]["starters"] - Y[2003]["aabye"]["rank"]                     # 85
out["later_starts"] = sum(1 for y in range(2010, 2017) if Y[y]["aabye"])                # 7
out["age_last_start"] = Y[2016]["age"]                                                  # 75
out["only_70s_years"] = sum(1 for y in range(2011, 2017) if Y[y]["aabye"].get("age_group_n") == 1)  # 6
out["fin_2016"], out["st_2016"] = Y[2016]["finishers"], Y[2016]["starters"]             # 81, 305
out["miles_per_day"] = 5000 / 365                                                       # 13.7 (the Guardian's 5,000 a year)
def wilson(k, n, z=1.96):
    p = k / n; c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * (c - h), 100 * (c + h)
out["rep_lo"], out["rep_hi"] = wilson(out["rep_fin"], out["rep_n"])
out["dnf_lo"], out["dnf_hi"] = wilson(out["dnf_fin"], out["dnf_n"])
# who he beat in 2003: age groups of the runners behind him (organizer's 2003 page, via the build's parser)
import sys as _s; _s.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "research/deathrace"))
try:
    import build as _b
    rows = _b.html_rows(_b.local(2003))
    out["behind_under40"] = sum(1 for c in rows if not (c[5].isdigit() and int(c[5]) <= 21) and "Aabye" not in c[0]
                                and c[4] in ("16-19", "20-29", "30-39"))
except Exception:
    out["behind_under40"] = D.get("behind_under40_2003")      # committed fallback when the cache is absent
print(json.dumps(out))
