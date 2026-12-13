#!/usr/bin/env python3
"""Payroll against market size, every season 1985-2025 (Issue 231's widget).

For each season and each of three rulers for "market size", fit
log(payroll) = a + b*log(market) across the clubs and bootstrap the clubs
(2,000 draws, seed 19) for 95% ranges on b and on r^2.

Rulers:
  pop     metro population (Census CBSA, 2023 counties held fixed; StatCan CMA)
  income  total personal income in the metro (BEA), i.e. people x earnings
  real    income divided by the metro's price level (BEA RPP), 2008 on

Clubs sharing a metro each get the whole metro, as in 231. Canadian clubs
enter the population ruler from 2001 (the first year of StatCan's consistent
series) and are left out of the two income rulers (no comparable measure).
Seasons 2017-2019 are missing: no full 30-club year-end list was readable.
Team-years with fewer than 20 salaried players in Lahman are dropped as
incomplete. 2020 is pro-rated to 60 games; on the log scale that shifts the
line down and leaves the slope alone.

    python3 research/payroll/history.py            # summary
    python3 research/payroll/history.py --write    # also writes data/payroll/history.json
"""
import csv
import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
D = REPO / "data/payroll"

METRO = json.load(open(D / "metro-income-pop-1985-2024.json"))["metros"]
CAN = json.load(open(D / "statcan-cma-pop-2001-2025.json"))["cma"]
AP20 = json.load(open(D / "ap-final-payrolls-2020-2023.json"))["seasons"]
AP25 = json.load(open(D / "ap-final-payrolls-2024-2025.json"))

# franchise -> (short label, metro) ; metro is a CBSA code or a Canadian CMA name
FR = {
    "ANA": ("Angels", "31080"), "ARI": ("Arizona", "38060"), "ATL": ("Atlanta", "12060"),
    "BAL": ("Baltimore", "12580"), "BOS": ("Boston", "14460"), "CHC": ("Cubs", "16980"),
    "CHW": ("White Sox", "16980"), "CIN": ("Cincinnati", "17140"),
    "CLE": ("Cleveland", "17410"), "COL": ("Colorado", "19740"), "DET": ("Detroit", "19820"),
    "FLA": ("Miami", "33100"), "HOU": ("Houston", "26420"), "KCR": ("Kansas City", "28140"),
    "LAD": ("Dodgers", "31080"), "MIL": ("Milwaukee", "33340"),
    "MIN": ("Minnesota", "33460"), "NYM": ("Mets", "35620"), "NYY": ("Yankees", "35620"),
    "OAK": ("Athletics", "41860"), "PHI": ("Philadelphia", "37980"),
    "PIT": ("Pittsburgh", "38300"), "SDP": ("San Diego", "41740"),
    "SEA": ("Seattle", "42660"), "SFG": ("San Francisco", "41860"),
    "STL": ("St. Louis", "41180"), "TBD": ("Tampa Bay", "45300"), "TEX": ("Texas", "19100"),
    "TOR": ("Toronto", "Toronto"), "WSN": ("Washington", "47900"),
}

def metro_of(fr, year):
    if fr == "WSN" and year <= 2004:
        return "Montréal"
    if fr == "OAK" and year >= 2025:
        return "40900"  # Sacramento
    return FR[fr][1]

AP_NAME = {  # AP spellings -> franchise
    "Arizona": "ARI", "Atlanta": "ATL", "Baltimore": "BAL", "Boston": "BOS",
    "Chicago Cubs": "CHC", "Chicago White Sox": "CHW", "Chi. White Sox": "CHW",
    "Cincinnati": "CIN", "Cleveland": "CLE", "Colorado": "COL", "Detroit": "DET",
    "Houston": "HOU", "Kansas City": "KCR", "L.A. Angels": "ANA", "L.A. Dodgers": "LAD",
    "Miami": "FLA", "Milwaukee": "MIL", "Minnesota": "MIN", "N.Y. Mets": "NYM",
    "N.Y. Yankees": "NYY", "Oakland": "OAK", "Athletics": "OAK", "Philadelphia": "PHI",
    "Pittsburgh": "PIT", "San Diego": "SDP", "San Francisco": "SFG", "Seattle": "SEA",
    "St. Louis": "STL", "Tampa Bay": "TBD", "Texas": "TEX", "Toronto": "TOR",
    "Washington": "WSN",
}

def payrolls():
    out = {}  # year -> {fr: dollars}
    dropped = []
    for r in csv.DictReader(open(D / "lahman-team-payroll-1985-2016.csv")):
        y = int(r["year"])
        if int(r["n_players"]) < 20:
            dropped.append(f'{y} {FR[r["franchID"]][0]} ({r["n_players"]} players)')
            continue
        out.setdefault(y, {})[r["franchID"]] = int(float(r["payroll"]))
    for y, s in AP20.items():
        out[int(y)] = {AP_NAME[k]: v for k, v in s["teams"].items()}
    cols = AP25["columns"]  # e.g. ["2025", "2024", "change"]
    for i, y in enumerate(cols[:2]):
        out[int(y.split("_")[-1])] = {AP_NAME[k]: v[i] for k, v in AP25["teams"].items()}
    return out, dropped

def market(m, year, ruler):
    """Return the market size, or None if this ruler has no value for it."""
    y = str(year)
    if m in CAN:
        return CAN[m].get(y) if ruler == "pop" else None
    rec = METRO[m]["years"].get(y)
    if not rec:
        return None
    if ruler == "pop":
        return rec.get("pop")
    if ruler == "income":
        return rec.get("income_k")
    if ruler == "real":
        return rec["income_k"] / (rec["rpp"] / 100) if rec.get("rpp") else None

def fit(pts):
    n = len(pts)
    mx = sum(p[0] for p in pts) / n; my = sum(p[1] for p in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    sxy = sum((x - mx) * (y - my) for x, y in pts)
    syy = sum((y - my) ** 2 for _, y in pts)
    b = sxy / sxx
    return my - b * mx, b, (sxy * sxy / (sxx * syy)) if syy else 0.0

def pct(v, q):
    v = sorted(v); k = (len(v) - 1) * q; f = math.floor(k)
    return v[f] + (v[min(f + 1, len(v) - 1)] - v[f]) * (k - f)

def run(draws=2000):
    pay, dropped = payrolls()
    rng = random.Random(19)
    seasons = {}
    for y in sorted(pay):
        clubs = []
        for fr, dollars in sorted(pay[y].items()):
            m = metro_of(fr, y)
            mk = {r: market(m, y, r) for r in ("pop", "income", "real")}
            clubs.append({"fr": fr, "club": FR[fr][0], "metro": METRO[m]["name"] if m in METRO else m,
                          "pay": dollars, **mk})
        fits = {}
        for r in ("pop", "income", "real"):
            pts = [(math.log(c[r]), math.log(c["pay"])) for c in clubs if c[r]]
            if len(pts) < 20:
                continue
            a, b, r2 = fit(pts)
            bs, r2s = [], []
            for _ in range(draws):
                s = [pts[rng.randrange(len(pts))] for _ in pts]
                if len({p[0] for p in s}) < 3:
                    continue
                _, bb, rr = fit(s)
                bs.append(bb); r2s.append(rr)
            fits[r] = {"n": len(pts), "a": a, "b": b, "r2": r2,
                       "b_lo": pct(bs, .025), "b_hi": pct(bs, .975),
                       "r2_lo": pct(r2s, .025), "r2_hi": pct(r2s, .975),
                       # what doubling the market buys, in percent
                       "dbl": 100 * (2 ** b - 1), "dbl_lo": 100 * (2 ** pct(bs, .025) - 1),
                       "dbl_hi": 100 * (2 ** pct(bs, .975) - 1)}
        seasons[y] = {"clubs": clubs, "fits": fits,
                      "median_pay": sorted(c["pay"] for c in clubs)[len(clubs) // 2]}
    return {"seasons": seasons, "dropped": dropped}

def eras(res, ruler, spans=((1985, 1994), (1995, 2006), (2007, 2016), (2020, 2025))):
    """Average slope by era (simple mean of the seasons' slopes)."""
    out = {}
    for lo, hi in spans:
        bs = [s["fits"][ruler]["b"] for y, s in res["seasons"].items()
              if lo <= y <= hi and ruler in s["fits"]]
        if bs:
            out[f"{lo}-{hi}"] = sum(bs) / len(bs)
    return out

if __name__ == "__main__":
    res = run()
    for y, s in res["seasons"].items():
        line = [f"{y}"]
        for r in ("pop", "income", "real"):
            f = s["fits"].get(r)
            line.append(f"{r}: b {f['b']:.2f} [{f['b_lo']:.2f},{f['b_hi']:.2f}] r2 {f['r2']:.2f} n{f['n']}"
                        if f else f"{r}: -")
        print("  ".join(line))
    print("dropped:", res["dropped"])
    for r in ("pop", "income", "real"):
        print(r, {k: round(v, 2) for k, v in eras(res, r).items()})
    if "--write" in sys.argv:
        slim = {"note": __doc__.strip().split("\n\n")[1], "dropped": res["dropped"],
                "seasons": {y: {"median_pay": s["median_pay"],
                                "fits": {r: {k: round(v, 4) if isinstance(v, float) else v
                                             for k, v in f.items()} for r, f in s["fits"].items()},
                                "clubs": [[c["club"], c["metro"], c["pay"],
                                           c["pop"], round(c["income"]) if c["income"] else None,
                                           round(c["real"]) if c["real"] else None]
                                          for c in s["clubs"]]}
                            for y, s in res["seasons"].items()}}
        json.dump(slim, open(D / "history.json", "w"), separators=(",", ":"))
        print("wrote", D / "history.json")
