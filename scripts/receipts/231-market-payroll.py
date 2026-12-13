#!/usr/bin/env python3
"""Receipt for queue/231-market-payroll.html (does a big market buy a big payroll? Tim's question).

Re-runs research/payroll/market.py on committed data only (data/payroll/*.json; Soto and 2026 opening-day figures are
AP-reported, read from data/payroll/ap-opening-day-2026.json)
and prints one JSON object of every printed estimate. The bootstrap is seeded,
so intervals reproduce exactly.
"""
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
r = json.loads(subprocess.run([sys.executable, str(REPO / "research/payroll/market.py"), "--json"],
                              capture_output=True, text=True, check=True).stdout)
g = r["gap_pct"]
keys = ["median_payroll_m", "mean_payroll_m", "r2_raw_pct", "r2_log_pct", "r2_log_lo_pct",
        "r2_log_hi_pct", "doubling_pct", "doubling_lo_pct", "doubling_hi_pct", "n_above",
        "ws_pay_m", "cubs_pay_m", "mets_pay_m", "yanks_pay_m", "phi_pay_m", "sd_pay_m", "mia_pay_m",
        "dodgers_pay_m", "mil_pay_m", "ny_metro_m", "sd_metro_m", "phi_metro_m", "mia_metro_m",
        "mil_metro_m", "ny_over_mil_metro", "mets_over_mil_pay", "ny_share_sxx_raw_pct",
        "ny_share_sxx_log_pct", "r2_raw_noNY_pct", "r2_log_noNY_pct", "raw_slope_per_million",
        "cap_flat_over", "cap_flat_shed_m", "cap_full_over", "cap_full_shed_m", "cap_full_mets_m",
        "cap_full_sd_m", "n_clubs"]
out = {k: r[k] for k in keys}
out.update({"gap_phi": g["Philadelphia"], "gap_sd": g["San Diego"], "gap_lad": g["L.A. Dodgers"],
            "gap_tor": g["Toronto"], "gap_mets": g["N.Y. Mets"], "gap_nyy": g["N.Y. Yankees"],
            "gap_cubs": g["Chicago Cubs"], "gap_ws": -g["Chi. White Sox"], "gap_mia": -g["Miami"],
            "gap_tb": -g["Tampa Bay"], "gap_mil": g["Milwaukee"]})
od = json.load(open(REPO / "data/payroll/ap-opening-day-2026.json"))
soto = od["soto_salary_2026"] / 1e6; p26 = od["payroll_opening_day_2026"]
out.update({"soto_2026_m": soto, "cle_2026_m": p26["Cleveland"] / 1e6, "mets_2026_m": p26["N.Y. Mets"] / 1e6,
            "soto_share_mets_2026_pct": 100 * soto / (p26["N.Y. Mets"] / 1e6),
            "soto_share_flat_cap_pct": 100 * soto / r["median_payroll_m"],
            "soto_share_mets_cap_pct": 100 * soto / r["cap_full_mets_m"],
            "soto_contract_m": od["soto_contract_total"] / 1e6, "soto_years": od["soto_contract_years"]})
sys.path.insert(0, str(REPO / "research/payroll"))
import history  # noqa: E402  (season-by-season fits behind payroll-markets.html)
hres = history.run()
eras = history.eras(hres, "pop")
def era_dbl(lo, hi):
    v = [s["fits"]["pop"]["dbl"] for y, s in hres["seasons"].items() if lo <= y <= hi]
    return sum(v) / len(v)
out.update({"hist_early_dbl_pct": era_dbl(1985, 1994), "hist_late_dbl_pct": era_dbl(2020, 2025)})
print(json.dumps(out))
