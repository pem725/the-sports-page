#!/usr/bin/env python3
"""Receipt for queue/224-marathon-front-middle.html (the front got faster, the middle slower).

Reads only committed summaries:
  data/marathon-depth.json      World Athletics year lists, 2001-2026 (fetch_marathon_depth.py)
  data/marathon-us-middle.json  ten US marathons 2000-2019, Zenodo 6959864, CC-BY 4.0
                                (marathon_us_middle.py)
  data/marathon-rank.json       per-year marks and percentiles (build_marathon_rank.py)
  data/marathon-middle.json     Berlin's official finisher counts (marathon_middle.py)
Prints one JSON object of every printed estimate.
"""
import bisect
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
D = json.loads((REPO / "data/marathon-depth.json").read_text())
M = json.loads((REPO / "data/marathon-us-middle.json").read_text())
R = json.loads((REPO / "data/marathon-rank.json").read_text())
B = json.loads((REPO / "data/marathon-middle.json").read_text())


def yr(sex, y):
    return next(r for r in D[sex] if r["year"] == y)


def beat(sex, y, hms):
    h, m, s = (int(x) for x in hms.split(":"))
    q = R["crowd"][sex][str(y)]["q"]
    return 100 - bisect.bisect_left(q, h * 3600 + m * 60 + s) / 2


def ahead(sex, y, hms):
    h, m, s = (int(x) for x in hms.split(":"))
    return bisect.bisect_left(R["elite"][sex][str(y)], h * 3600 + m * 60 + s)


ends = {(e["race"], e["sex"]): e for e in M["early_vs_late"]}
out = dict(
    sub210_2001=yr("men", 2001)["2:10:00"]["perfs"],
    sub210_2016=yr("men", 2016)["2:10:00"]["perfs"],
    sub210_2025=yr("men", 2025)["2:10:00"]["perfs"],
    sub210_2026=yr("men", 2026)["2:10:00"]["perfs"],
    sub205_2001=yr("men", 2001)["2:05:00"]["perfs"],
    sub205_2026=yr("men", 2026)["2:05:00"]["perfs"],
    sub215_2001=yr("men", 2001)["2:15:00"]["perfs"],
    sub215_2026=yr("men", 2026)["2:15:00"]["perfs"],
    usa215_2001=yr("men", 2001)["2:15:00"]["usa_athletes"],
    usa215_2026=yr("men", 2026)["2:15:00"]["usa_athletes"],
    w220_2001=yr("women", 2001)["2:20:00"]["perfs"],
    w220_2026=yr("women", 2026)["2:20:00"]["perfs"],
    w225_2001=yr("women", 2001)["2:25:00"]["perfs"],
    w225_2026=yr("women", 2026)["2:25:00"]["perfs"],
    us_finishers=sum(r["n"] for r in M["rows"] if r["race"] == "ALL"),
    men_middle_slower=M["summary_M"]["middle_slower"],
    women_middle_slower=M["summary_F"]["middle_slower"],
    men_top1_faster=M["summary_M"]["top1_faster"],
    women_top1_faster=M["summary_F"]["top1_faster"],
    men_median_change=ends[("ALL", "M")]["median_change"],
    women_median_change=ends[("ALL", "F")]["median_change"],
    men_top1_change=ends[("ALL", "M")]["top1_change"],
    women_top1_change=ends[("ALL", "F")]["top1_change"],
    beat500_2000=beat("men", 2000, "5:00:00"),
    beat500_2019=beat("men", 2019, "5:00:00"),
    beat330_2000=beat("men", 2000, "3:30:00"),
    beat330_2019=beat("men", 2019, "3:30:00"),
    ahead212_2001=ahead("men", 2001, "2:12:00"),
    ahead212_2026=ahead("men", 2026, "2:12:00"),
    berlin_1974=B["finishers"]["1974"]["men"] + B["finishers"]["1974"]["women"],
    berlin_2019=B["finishers"]["2019"]["men"] + B["finishers"]["2019"]["women"],
)
out["sub210_growth"] = out["sub210_2025"] / out["sub210_2001"]
out["us_finishers_m"] = out["us_finishers"] / 1e6
out["men_top1_gain"] = -out["men_top1_change"]
out["women_top1_gain"] = -out["women_top1_change"]
print(json.dumps(out))
