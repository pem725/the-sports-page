#!/usr/bin/env python3
"""Receipt for queue/242-bench-to-field.html.

Reads the frozen, name-free files under research/portal-paths/ (built by
research/portal-paths/build.py from CollegeFootballData, fetched 2026-12-29):
  defenders.csv  every defender in the 2026 portal class (left after the 2025 season)
  stayers.csv    power-conference defenders with a 2025 stat line who did not enter the portal
  flows.csv      the whole class, counted by tier left and tier joined

Rules:
  * "A regular" = 25 or more total tackles in a season (--threshold to change it).
  * "A backup who played" = 1 to 24 tackles in 2025.
  * Next-year rates count players who appear in the 2026 box scores at their 2026 school.
  * 95% ranges are Wilson intervals.
Prints one JSON object; --figure prints the chart rows.
"""
import csv, json, math, pathlib, sys
D = pathlib.Path(__file__).resolve().parents[2] / "research/portal-paths"
REG = int(sys.argv[sys.argv.index("--threshold") + 1]) if "--threshold" in sys.argv else 25
def wilson(x, n, z=1.96):
    p = x / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (c - h)), round(100 * (c + h))
M = list(csv.DictReader(open(D / "defenders.csv")))
S = list(csv.DictReader(open(D / "stayers.csv")))
F = list(csv.DictReader(open(D / "flows.csv")))
t25 = lambda r: int(r["tackles_2025"]); t26 = lambda r: int(r["tackles_2026"])
found = lambda r: r["found_2026"] == "1"
path = lambda o, d: [r for r in M if r["origin_tier"] == o and r["dest_tier"] == d]
backup = lambda G: [r for r in G if 1 <= t25(r) < REG]
out = {}
def next_year(G, k):
    f = [r for r in G if found(r)]; x = sum(t26(r) >= REG for r in f)
    out[f"{k}_n"] = len(f); out[f"{k}_reg_n"] = x
    out[f"{k}_reg"] = round(100 * x / len(f)); out[f"{k}_lo"], out[f"{k}_hi"] = wilson(x, len(f))
next_year(backup(path("P4", "G5")), "down")
next_year(backup(path("P4", "P4")), "side")
next_year(backup(S), "stay")
up = path("G5", "P4"); b = sum(t25(r) >= REG for r in up); out["up_total"] = len(up)
out["up_before"] = round(100 * b / len(up))
next_year(up, "up")
dn = path("P4", "G5"); out["dn_n"] = len(dn); out["dn_before_n"] = sum(t25(r) >= REG for r in dn)
cnt = lambda g, o=None, d=None: sum(int(r["n"]) for r in F if r["group"] == g and (o is None or r["origin_tier"] == o) and (d is None or r["dest_tier"] == d))
out["class_n"] = cnt("all")
out["ol_p4_n"] = cnt("OL", "P4"); out["ol_p4_down"] = cnt("OL", "P4", "G5") + cnt("OL", "P4", "FCS")
out["ol_p4_side"] = cnt("OL", "P4", "P4")
out["ol_g5_up"] = cnt("OL", "G5", "P4"); out["ol_g5_n"] = cnt("OL", "G5")
# Does the gap survive a different line for "regular"?
for alt in (20, 30):
    for k, G in (("down", path("P4", "G5")), ("stay", S)):
        f = [r for r in G if 1 <= t25(r) < alt and found(r)]
        out[f"{k}_reg_{alt}"] = round(100 * sum(t26(r) >= alt for r in f) / len(f))
if "--figure" in sys.argv:
    print(json.dumps([[k, out[f"{k}_reg"], out[f"{k}_lo"], out[f"{k}_hi"], out[f"{k}_n"]] for k in ("down", "side", "stay")]))
else:
    print(json.dumps(out))
