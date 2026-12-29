#!/usr/bin/env python3
"""Build research/portal-paths/defenders.csv from the CollegeFootballData cache.

Inputs (private cache, fetched 2026-12-29, 5 calls on the paper's key):
  ~/.cache/sports-page/cfbd/portal/portal_2026.json   the 2026 portal class (left after the 2025 season)
  ~/.cache/sports-page/cfbd/portal/fbs_2025.json      FBS conferences in 2025
  ~/.cache/sports-page/cfbd/portal/pstats_2025.json   player season stats 2025
  ~/.cache/sports-page/cfbd/portal/pstats_2026.json   player season stats 2026

Writes one row per defender, NO NAMES: path, group, tackles before and after.
Also writes stayers.csv: power-conference defenders who did not enter the portal.

Tiers: P4 = SEC, Big Ten, Big 12, ACC, plus Notre Dame. G5 = rest of FBS. FCS = everything else.
FCS players get stats in this feed only from games against FBS teams, so FCS
origins and destinations are kept for the flow counts but dropped from the tackle tests.
"""
import csv, json, collections, unicodedata, re, pathlib
C = pathlib.Path.home() / ".cache/sports-page/cfbd/portal"
OUT = pathlib.Path(__file__).resolve().parent
fbs = {t["school"]: t["conference"] for t in json.load(open(C / "fbs_2025.json"))}
P4 = {"SEC", "Big Ten", "Big 12", "ACC"}
def tier(s):
    if s is None: return "none"
    if s == "Notre Dame": return "P4"
    c = fbs.get(s)
    return "P4" if c in P4 else ("G5" if c else "FCS")
def norm(n): return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", n).lower())
GROUP = {"DL": "DL", "DE": "DL", "DT": "DL", "EDGE": "DL", "LB": "LB", "ILB": "LB", "OLB": "LB",
         "DB": "DB", "CB": "DB", "S": "DB"}
OL = {"OL", "OT", "OG", "C", "IOL"}
def tackles(y):
    d = {}
    for r in json.load(open(C / f"pstats_{y}.json")):
        if r["category"] == "defensive" and r["statType"] == "TOT":
            k = (norm(r["player"]), r["team"])
            d[k] = d.get(k, 0) + float(r["stat"])
    return d
t25, t26 = tackles(2025), tackles(2026)
portal = json.load(open(C / "portal_2026.json"))
moved = set()
flows = collections.Counter()
with open(OUT / "defenders.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["origin_tier", "dest_tier", "group", "stars", "tackles_2025", "tackles_2026", "found_2026"])
    for p in portal:
        o, d = tier(p["origin"]), tier(p["destination"])
        pos = p["position"] or ""
        flows[(("OL" if pos in OL else "all"), o, d)] += 1
        if pos in OL: flows[("all", o, d)] += 1
        n = norm(p["firstName"] + p["lastName"]); moved.add((n, p["origin"]))
        if pos not in GROUP: continue
        b = t25.get((n, p["origin"]), 0)
        a = t26.get((n, p["destination"])) if p["destination"] else None
        w.writerow([o, d, GROUP[pos], p["stars"] or "", int(b), "" if a is None else int(a), int(a is not None)])
# Stayers: P4 defenders with a 2025 row who did not enter the portal; found again at the same school in 2026?
with open(OUT / "stayers.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["tackles_2025", "tackles_2026", "found_2026"])
    for (n, team), b in t25.items():
        if tier(team) != "P4" or (n, team) in moved: continue
        a = t26.get((n, team))
        w.writerow([int(b), "" if a is None else int(a), int(a is not None)])
with open(OUT / "flows.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["group", "origin_tier", "dest_tier", "n"])
    for (g, o, d), n in sorted(flows.items()): w.writerow([g, o, d, n])
print("wrote", OUT)
