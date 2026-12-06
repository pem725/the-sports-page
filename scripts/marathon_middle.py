#!/usr/bin/env python3
"""The middle of the marathon pack: Berlin, from the official counts and the public results.

    python3 scripts/marathon_middle.py        # writes data/marathon-middle.json

Two sources, both re-read on every run:
  1. Berlin Marathon's official PDF of entries, starters and finishers since 1974
     (bmw-berlin-marathon.com, BM24-Melde-Starter-innen-und-Zielzahlen-seit-1974.pdf),
     cached at data/private/berlin/zahlen.pdf. Runners only (no wheelchair or handbike).
     KNOWN TYPO in the PDF: 2022 women's finishers repeats 2021's 6,366 against 11,788
     starters; that cell is set to None, never used.
  2. Every finisher's net time, 2005-2013, from github.com/hmelberg/berlin-marathon (the
     race's own API; names hashed). That repository carries no license, so the raw files
     stay in data/private/berlin/ and only yearly summaries are written here.

Limit, stated: 2005-2013 is all the public per-runner data we have. The big slowdown in
average times that RunRepeat reports (about 3:52 in 1986 to 4:33 in 2018, worldwide)
happened mostly before 2001, outside this window.
"""
import csv
import json
import pathlib
import re
import subprocess
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
PRIV = REPO / "data/private/berlin"
PDF_URL = ("https://bmw-berlin-marathon.com/fileadmin/media/events/berlinmarathon/PDFs/"
           "BM24-Melde-Starter-innen-und-Zielzahlen-seit-1974.pdf")
CSV_URL = "https://raw.githubusercontent.com/hmelberg/berlin-marathon/master/{y}.csv"


def fetch(url, path):
    if not path.exists():
        PRIV.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    return path


def finishers():
    txt = subprocess.run(["pdftotext", "-layout", str(fetch(PDF_URL, PRIV / "zahlen.pdf")), "-"],
                         capture_output=True, text=True, check=True).stdout
    out, yr = {}, None
    for ln in txt.splitlines():
        m = re.match(r"\s+(\d{4})\s+(Gemeldet|Gestartet|Im Ziel)\s+([\d.]+)\s+([\d.]+)", ln)
        m2 = re.match(r"\s+(Gemeldet|Gestartet|Im Ziel)\s+([\d.]+)\s+([\d.]+)", ln)
        if m:
            yr, key, a, b = int(m.group(1)), m.group(2), m.group(3), m.group(4)
        elif m2 and yr:
            key, a, b = m2.groups()
        else:
            continue
        if key == "Im Ziel":
            out[yr] = dict(men=int(a.replace(".", "")), women=int(b.replace(".", "")))
    if 2022 in out and 2021 in out and out[2022]["women"] == out[2021]["women"]:
        out[2022]["women"] = None                      # the PDF's copy error, see docstring
    return dict(sorted(out.items()))


def results():
    rows = []
    for y in range(2005, 2014):
        R = list(csv.DictReader(open(fetch(CSV_URL.format(y=y), PRIV / f"{y}.csv"))))
        for sex, lab in (("M", "men"), ("W", "women")):
            t = sorted(int(float(r["netTime"])) for r in R if r["sex"] == sex and r["netTime"] not in ("", "0"))
            q = lambda p: t[int(p * (len(t) - 1))]  # noqa: E731
            rows.append(dict(year=y, sex=lab, finishers=len(t), median=q(.5), top1pct=q(.01), top10pct=q(.1),
                             p90=q(.9), under_3h=sum(x < 10800 for x in t)))
    return rows


if __name__ == "__main__":
    d = dict(finishers=finishers(), results_2005_2013=results(),
             note="times in seconds; see scripts/marathon_middle.py for sources and limits")
    (REPO / "data/marathon-middle.json").write_text(json.dumps(d, indent=1))
    f = d["finishers"]
    print("Berlin finishers (runners):", {y: f[y] for y in (1974, 1988, 2000, 2019) if y in f})
    for r in d["results_2005_2013"]:
        if r["sex"] == "men":
            print(r["year"], "men median", f"{r['median']//3600}:{r['median']%3600//60:02d}", "finishers", r["finishers"])
