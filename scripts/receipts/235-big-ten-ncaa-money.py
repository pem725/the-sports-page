"""Receipt for Issue 235: has the Big Ten passed the NCAA in revenue? (Once: fiscal 2020.)
Reads data/ncaa/conference-revenue.csv (Form 990 line 12 and the NCAA's audited statements),
data/ncaa/nocera-2011-plan.json (CPI-U annual averages) and data/eada/eada-panel.csv
(the 18 current Big Ten schools' athletic departments). Prints every number the piece prints."""
import csv, json, pathlib

root = pathlib.Path(__file__).resolve().parents[2]
rev = {}
for r in csv.DictReader(open(root / "data/ncaa/conference-revenue.csv")):
    if r["total_revenue_usd"]:
        rev[(r["entity"], int(r["fiscal_year"]))] = int(r["total_revenue_usd"])
B, S = "Big Ten Conference (Form 990)", "Southeastern Conference (Form 990)"
N990, NAUD = "NCAA (Form 990)", "NCAA (audited GAAP)"
cpi = json.loads((root / "data/ncaa/nocera-2011-plan.json").read_text())["cpi_u_annual"]
prices = cpi["2025"] / cpi["2011"]

b25, n25, s25 = rev[(B, 2025)], rev[(NAUD, 2025)], rev[(S, 2025)]
b11, n11 = rev[(B, 2011)], rev[(N990, 2011)]
b_mult, n_mult = b25 / b11, n25 / n11

# The 18 schools in the Big Ten in 2024-25, by federal unit id (EADA year = end of the school year).
B1G = {204796, 214777, 170976, 123961, 181464, 240444, 151351, 153658, 236948,
       145637, 110662, 186380, 209551, 171100, 174066, 243780, 147767, 163286}
dept = {2011: 0, 2025: 0}
seen = {2011: 0, 2025: 0}
for r in csv.DictReader(open(root / "data/eada/eada-panel.csv")):
    y = int(r["year"])
    if y in dept and int(r["unitid"]) in B1G:
        dept[y] += float(r["grand_total_revenue"]); seen[y] += 1
assert seen == {2011: 18, 2025: 18}, seen

print(json.dumps({
    "b1g_cents_2011": round(100 * b11 / n11),
    "b1g_cents_2025": round(100 * b25 / n25),
    "sec_cents_2025": round(100 * s25 / n25),
    "b1g_2025_bn": round(b25 / 1e9, 1),
    "ncaa_2025_bn": round(n25 / 1e9, 1),
    "sec_2025_bn": round(s25 / 1e9, 1),
    "gap_same_year_m": round((n25 - b25) / 1e6),
    "gap_mixed_year_m": round((b25 - rev[(NAUD, 2024)]) / 1e6),
    "ncaa_2024_bn": round(rev[(NAUD, 2024)] / 1e9, 1),
    "b1g_2011_m": round(b11 / 1e6),
    "ncaa_2011_m": round(n11 / 1e6),
    "b1g_mult": round(b_mult, 1),
    "b1g_mult_real": round(b_mult / prices, 1),
    "ncaa_mult": round(n_mult, 1),
    "ncaa_real_pct": round(100 * (n_mult / prices - 1)),
    "prices_pct": round(100 * (prices - 1)),
    "ncaa_2020_m": round(rev[(N990, 2020)] / 1e6),
    "b1g_2020_m": round(rev[(B, 2020)] / 1e6),
    "sec_2020_m": round(rev[(S, 2020)] / 1e6),
    "b1g_depts_2011_bn": round(dept[2011] / 1e9, 1),
    "b1g_depts_2025_bn": round(dept[2025] / 1e9, 1),
}))
