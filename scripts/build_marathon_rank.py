#!/usr/bin/env python3
"""Data and page for "Where would your time have ranked?" (the marathon widget).

    python3 scripts/build_marathon_rank.py

Reads only data already pulled (nothing is fetched here):
  - data/private/wa-cache/   World Athletics year lists (scripts/fetch_marathon_depth.py):
                             every performance under 2:15 (men) / 2:30 (women), 2001-2026
  - data/private/zenodo/     ten US marathons 2000-2019, 3.3 million finishers
                             (Colorado School of Mines, Zenodo 6959864, CC-BY 4.0)

Writes data/marathon-rank.json and inlines it into published/marathon-rank.html between
the /*RANK_DATA*/ markers, so the page works offline and cannot drift from this script.

  elite:  for each year and sex, every listed mark in seconds (sorted). A time's world rank
          that year = 1 + the number of performances faster than it. Valid only below the
          cut the list was read to (men 2:15:00, women 2:30:00); the page says so.
  crowd:  for each year and sex, the finishing time at every half percentile (0, 0.5 ... 100)
          across the ten races pooled. "Faster than X of every 100 finishers."
"""
import collections
import csv
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import fetch_marathon_depth as F  # noqa: E402

CACHE = REPO / "data/private/wa-cache"
ZEN = REPO / "data/private/zenodo/all_marathons_final.csv"
PAGE = REPO / "published/marathon-rank.html"
LIMIT = {"men": F.secs("2:15:00"), "women": F.secs("2:30:00")}


def elite():
    out = {"men": {}, "women": {}}
    for f in sorted(CACHE.glob("*.html")):
        sex, year, _ = f.stem.split("-")
        out[sex].setdefault(year, []).extend(s for s, _a, _n in F.rows(f.read_text()) if s < LIMIT[sex])
    return {sex: {y: sorted(v) for y, v in sorted(ys.items())} for sex, ys in out.items()}


def crowd():
    by = collections.defaultdict(list)
    with open(ZEN, errors="replace", newline="") as f:
        for d in csv.DictReader(f):
            try:
                m = float(d["Time"])
            except (TypeError, ValueError):
                continue
            sex = (d.get("Sex") or "").strip().upper()[:1]
            if 120 <= m <= 600 and sex in ("M", "F"):
                by[("men" if sex == "M" else "women", d["Year"])].append(m)
    out = {"men": {}, "women": {}}
    for (sex, y), t in sorted(by.items()):
        t.sort()
        out[sex][y] = dict(n=len(t), q=[round(60 * t[int(p / 200 * (len(t) - 1))]) for p in range(201)])
    return out


if __name__ == "__main__":
    d = dict(elite=elite(), crowd=crowd(), limit=LIMIT,
             credit=("World Athletics top lists (marathon, all performances); ten US marathons 2000-2019, "
                     "Colorado School of Mines, Zenodo 6959864, CC-BY 4.0"))
    (REPO / "data/marathon-rank.json").write_text(json.dumps(d, separators=(",", ":")))
    for sex in ("men", "women"):
        e = d["elite"][sex]
        print(sex, "elite years", min(e), "-", max(e), "marks", sum(map(len, e.values())),
              "| crowd years", min(d["crowd"][sex]), "-", max(d["crowd"][sex]))
    if PAGE.exists():
        html = PAGE.read_text()
        new, n = re.subn(r"/\*RANK_DATA\*/.*?/\*END_RANK_DATA\*/",
                         lambda m: "/*RANK_DATA*/" + json.dumps(d, separators=(",", ":")) + "/*END_RANK_DATA*/",
                         html, count=1, flags=re.S)
        if n != 1:
            raise SystemExit("marathon-rank.html: data markers not found")
        PAGE.write_text(new)
        print("injected into", PAGE.relative_to(REPO))
