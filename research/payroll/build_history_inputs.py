#!/usr/bin/env python3
"""Build the committed inputs for the payroll-vs-market history (Issue 231's widget).

One-time extraction from public downloads into small committed files, so the
receipt and the page builder read only committed data. Re-run it with a fresh
download folder when a new year lands.

    python3 research/payroll/build_history_inputs.py DOWNLOAD_DIR

DOWNLOAD_DIR must hold:
  lahman/lahman_team_payroll.csv   Lahman 14.0 Salaries summed by team-year
                                   (R: library(Lahman); aggregate(salary~yearID+teamID))
  ap/*.html                        theScore pages carrying the AP final-payroll lists
  bea/CAINC1/CAINC1_*_1969_2025.csv  BEA county personal income + population
  bea/MARPP/MARPP_MSA_2008_2025.csv  BEA regional price parities by metro
  census/list1_2023.csv            Census 2023 CBSA delineation (county -> CBSA)
  statcan/17100148/17100148.csv    StatCan CMA population, 2021 boundaries

Writes data/payroll/:
  lahman-team-payroll-1985-2016.csv, ap-final-payrolls-2020-2023.json,
  metro-income-pop-1985-2024.json, statcan-cma-pop-2001-2025.json
"""
import csv
import glob
import html
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "data/payroll"
DL = pathlib.Path(sys.argv[1])

CBSAS = {  # the metros MLB has played in since 1985 (US side)
    "12060": "Atlanta", "12580": "Baltimore", "14460": "Boston", "16980": "Chicago",
    "17140": "Cincinnati", "17410": "Cleveland", "19100": "Dallas-Fort Worth",
    "19740": "Denver", "19820": "Detroit", "26420": "Houston", "28140": "Kansas City",
    "31080": "Los Angeles", "33100": "Miami", "33340": "Milwaukee",
    "33460": "Minneapolis-St. Paul", "35620": "New York", "37980": "Philadelphia",
    "38060": "Phoenix", "38300": "Pittsburgh", "40900": "Sacramento",
    "41180": "St. Louis", "41740": "San Diego", "41860": "San Francisco-Oakland",
    "42660": "Seattle", "45300": "Tampa", "47900": "Washington",
}

# ---- Lahman: copy, flagging thin team-years ---------------------------------
rows = list(csv.DictReader(open(DL / "lahman/lahman_team_payroll.csv")))
with open(OUT / "lahman-team-payroll-1985-2016.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["year", "franchID", "team", "payroll", "n_players"])
    for r in rows:
        w.writerow([r["yearID"], r["franchID"], r["name"], r["salary"], r["n"]])

# ---- AP final payrolls carried by theScore ----------------------------------
AP_PAGES = {
    2020: ("s2074488.html", "https://www.thescore.com/mlb/news/2074488",
           "PRO-RATED for a 60-game season (60/162 of full salaries)"),
    2021: ("s2257301.html", "https://www.thescore.com/mlb/news/2257301", ""),
    2022: ("q2550808.html", "https://www.thescore.com/mlb/news/2550808", ""),
    2023: ("s2905539.html", "https://www.thescore.com/mlb/news/2905539", ""),
}
ap = {"source": "Commissioner's office final payrolls (40-man rosters), as published by "
      "the Associated Press and carried by theScore; table read from each page's "
      "description field. Cross-checks: the 2023 list matches worldbaseball.com and the "
      "2023 column of the 2024-vs-2023 list on all 30 clubs.", "seasons": {}}
for yr, (fn, url, note) in AP_PAGES.items():
    p = DL / "ap" / fn
    if not p.exists():
        print("missing", p); continue
    t = html.unescape(p.read_text())
    m = re.search(r'"description":"(.*?)","url"', t)
    body = m.group(1).replace("\\n", "\n")
    lines = [x.strip() for x in body.split("\n") if x.strip()]
    teams = {}
    for a, b in zip(lines, lines[1:]):
        if re.fullmatch(r"\$?[\d,.]+", b) and not re.fullmatch(r"\$?[\d,.]+", a):
            teams[a] = int(re.sub(r"[^\d]", "", b))  # the 2021 page types some commas as periods
    total = teams.pop("Total", None)
    assert len(teams) == 30, (yr, len(teams))
    if total:
        assert abs(sum(teams.values()) - total) < 5000, (yr, sum(teams.values()), total)
    ap["seasons"][str(yr)] = {"url": url, "note": note, "total": total, "teams": teams}
json.dump(ap, open(OUT / "ap-final-payrolls-2020-2023.json", "w"), indent=1)

# ---- BEA county income + population, summed to 2023 CBSAs -------------------
deln = list(csv.DictReader(open(DL / "census/list1_2023.csv")))
county2cbsa, va_names = {}, {}
for r in deln:
    code = r["CBSA Code"]
    if code not in CBSAS:
        continue
    fips = f'{int(float(r["FIPS State Code"])):02d}{int(float(r["FIPS County Code"])):03d}'
    county2cbsa[fips] = code
    if fips.startswith("51"):
        va_names[r["County/County Equivalent"].replace(" County", "").replace(" city", "")] = code

def cbsa_for(fips, name):
    if fips in county2cbsa:
        return county2cbsa[fips]
    if fips.startswith("519"):  # BEA folds Virginia independent cities into counties
        first = re.split(r"[,+]", name.split(",")[0] if ", VA" in name else name)[0].strip()
        first = first.replace(" (Independent City)", "")
        return va_names.get(first)
    return None

YEARS = [str(y) for y in range(1985, 2026)]
pi = {c: {y: 0 for y in YEARS} for c in CBSAS}
pop = {c: {y: 0 for y in YEARS} for c in CBSAS}
used = {c: [] for c in CBSAS}
for fn in glob.glob(str(DL / "bea/CAINC1/CAINC1_??_1969_2025.csv")):
    for r in csv.DictReader(open(fn, encoding="latin-1")):
        fips = (r["GeoFIPS"] or "").strip().strip('"')
        if not fips or r["LineCode"] not in ("1", "2"):
            continue
        c = cbsa_for(fips, r["GeoName"])
        if not c:
            continue
        if r["LineCode"] == "1":
            used[c].append(r["GeoName"])
        tgt = pi if r["LineCode"] == "1" else pop
        for y in YEARS:
            v = (r.get(y) or "").strip()
            if re.fullmatch(r"-?\d+", v):
                tgt[c][y] += int(v)
            else:
                tgt[c][y] = None if tgt[c][y] in (0, None) else tgt[c][y]
# drop years the file does not yet carry
metro = {}
for c, nm in CBSAS.items():
    metro[c] = {"name": nm, "counties": len(set(used[c])), "years": {}}
    for y in YEARS:
        if pop[c][y] and pi[c][y]:
            metro[c]["years"][y] = {"pop": pop[c][y], "income_k": pi[c][y]}

rpp = {}
for r in csv.DictReader(open(DL / "bea/MARPP/MARPP_MSA_2008_2025.csv", encoding="latin-1")):
    fips = (r["GeoFIPS"] or "").strip().strip('"')
    if fips in CBSAS and r["LineCode"].strip() == "1":
        for y in YEARS:
            v = (r.get(y) or "").strip()
            if re.fullmatch(r"[\d.]+", v):
                metro[fips]["years"].setdefault(y, {})["rpp"] = float(v)

json.dump({
    "source": "U.S. Bureau of Economic Analysis, CAINC1 (county personal income and "
              "population, 1969-2025 release) summed to 2023 CBSA delineations from the "
              "Census Bureau (list1_2023), so every year uses the same counties; MARPP "
              "regional price parities (all items, US = 100) by metro, 2008 on. "
              "https://apps.bea.gov/regional/zip/CAINC1.zip , "
              "https://apps.bea.gov/regional/zip/MARPP.zip , "
              "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx",
    "units": {"pop": "persons", "income_k": "thousands of current dollars", "rpp": "index, US=100"},
    "metros": metro}, open(OUT / "metro-income-pop-1985-2024.json", "w"), indent=0)

# ---- StatCan CMA population --------------------------------------------------
can = {}
for r in csv.DictReader(open(DL / "statcan/17100148/17100148.csv", encoding="utf-8-sig")):
    if r["Gender"] == "Total - gender" and r["Age group"] == "All ages" and r["GEO"] in (
            "Toronto (CMA), Ontario", "Montréal (CMA), Quebec"):
        can.setdefault(r["GEO"].split(" (")[0], {})[r["REF_DATE"]] = int(r["VALUE"])
json.dump({"source": "Statistics Canada table 17-10-0148-01, population estimates on "
           "July 1, CMAs (2021 boundaries), all ages, total gender. "
           "https://www150.statcan.gc.ca/n1/tbl/csv/17100148-eng.zip",
           "cma": can}, open(OUT / "statcan-cma-pop-2001-2025.json", "w"), indent=1)

for c, m in metro.items():
    ys = sorted(m["years"])
    print(c, m["name"], m["counties"], ys[0], ys[-1],
          m["years"]["2024"]["pop"] if "2024" in m["years"] else None)
print("AP seasons:", list(ap["seasons"]))
print("Canada:", {k: (min(v), max(v)) for k, v in can.items()})
