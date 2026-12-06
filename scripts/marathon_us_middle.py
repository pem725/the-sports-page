#!/usr/bin/env python3
"""The middle of the pack in ten big US marathons, 2000-2019.

    python3 scripts/marathon_us_middle.py        # writes data/marathon-us-middle.json

Source: "Marathon Data 2000-2019", Colorado School of Mines, Zenodo record 6959864,
CC-BY 4.0 (credit it wherever the numbers appear). Chicago, California International,
Honolulu, Houston, Philadelphia, Marine Corps, Twin Cities, New York, Los Angeles and
Grandma's; 3.3 million finishers. The 354 MB file stays in data/private/zenodo/; only
yearly summaries are committed. Time is the file's 'Time' column (minutes).

For each race, year and sex: finishers, the median, the top 1% and top 10% marks, the
90th percentile, and the share under 3:00 / over 5:00. Plus the ten races pooled.
"""
import collections
import csv
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[1]
SRC = REPO / "data/private/zenodo/all_marathons_final.csv"


def q(t, p):
    return t[int(p * (len(t) - 1))]


def summary(t):
    t.sort()
    return dict(n=len(t), median=round(q(t, .5), 1), top1=round(q(t, .01), 1), top10=round(q(t, .1), 1),
                p90=round(q(t, .9), 1), under3h=round(100 * sum(x < 180 for x in t) / len(t), 1),
                over5h=round(100 * sum(x >= 300 for x in t) / len(t), 1))


if __name__ == "__main__":
    by = collections.defaultdict(list)
    bad = 0
    with open(SRC, errors="replace", newline="") as f:
        for d in csv.DictReader(f):
            try:
                m = float(d["Time"])
            except (TypeError, ValueError):
                bad += 1
                continue
            if not 120 <= m <= 600:            # outside 2:00-10:00 is a parsing error, not a runner
                bad += 1
                continue
            sex = (d.get("Sex") or "").strip().upper()[:1]
            if sex not in ("M", "F"):
                continue
            y, race = int(d["Year"]), d["Marathon"].strip()
            by[(race, y, sex)].append(m)
            by[("ALL", y, sex)].append(m)
    out = dict(source="Marathon Data 2000-2019, Colorado School of Mines, Zenodo 6959864, CC-BY 4.0",
               unit="minutes", dropped_rows=bad,
               rows=[dict(race=r, year=y, sex=s, **summary(t)) for (r, y, s), t in sorted(by.items())])
    # Early vs late, three-year averages so one hot or cold race day cannot set the answer:
    # 2000-02 against 2017-19, per race and sex, in minutes (positive = slower).
    import statistics as st
    ends = []
    for race in sorted({r for (r, _, _) in by}):
        for sex in ("M", "F"):
            e = [by[(race, y, sex)] for y in (2000, 2001, 2002) if (race, y, sex) in by]
            l = [by[(race, y, sex)] for y in (2017, 2018, 2019) if (race, y, sex) in by]
            if e and l:
                ends.append(dict(race=race, sex=sex,
                                 median_change=round(st.mean(q(x, .5) for x in l) - st.mean(q(x, .5) for x in e), 1),
                                 top1_change=round(st.mean(q(x, .01) for x in l) - st.mean(q(x, .01) for x in e), 1)))
    out["early_vs_late"] = ends
    for sex in ("M", "F"):
        rs = [x for x in ends if x["sex"] == sex and x["race"] != "ALL"]
        out[f"summary_{sex}"] = dict(races=len(rs), middle_slower=sum(x["median_change"] > 0 for x in rs),
                                     top1_faster=sum(x["top1_change"] < 0 for x in rs))
    (REPO / "data/marathon-us-middle.json").write_text(json.dumps(out, indent=1))
    fmt = lambda m: f"{int(m)//60}:{int(m)%60:02d}"  # noqa: E731
    print(f"dropped {bad} rows", out["summary_M"], out["summary_F"])
    for r in out["rows"]:
        if r["race"] == "ALL":
            print(r["year"], r["sex"], f"n={r['n']:>7}", "median", fmt(r["median"]), "top1%", fmt(r["top1"]),
                  "top10%", fmt(r["top10"]), f"sub3 {r['under3h']}%  over5 {r['over5h']}%")
