"""Does a big market buy a big payroll?  (Tim's question, Issue 231)

Official 2025 payrolls (commissioner's office via AP) against each club's
metro population (Census Vintage 2024; Toronto from StatCan 2021).
Two-club markets give each club the whole metro: both sell to all of it.

Fits payroll on metro two ways -- raw dollars on raw people, and log on log --
to show what the transformation buys. Bootstraps clubs (4,000 draws, seed 19)
for the slope's 95% range. Then runs Tim's hard cap.

    python3 research/payroll/market.py          # report
    python3 research/payroll/market.py --json   # for the receipt
"""
import json, math, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAY = json.load(open(ROOT / "data/payroll/ap-final-payrolls-2024-2025.json"))
CEN = json.load(open(ROOT / "data/payroll/census-metro-pop-2024.json"))

CBSA = {  # club -> Census CBSA code
    "N.Y. Mets": "35620", "N.Y. Yankees": "35620", "L.A. Dodgers": "31080",
    "L.A. Angels": "31080", "Chicago Cubs": "16980", "Chi. White Sox": "16980",
    "San Francisco": "41860", "Texas": "19100", "Houston": "26420",
    "Washington": "47900", "Miami": "33100", "Philadelphia": "37980",
    "Atlanta": "12060", "Boston": "14460", "Arizona": "38060",
    "Seattle": "42660", "Minnesota": "33460", "San Diego": "41740",
    "Tampa Bay": "45300", "Colorado": "19740", "Baltimore": "12580",
    "St. Louis": "41180", "Pittsburgh": "38300", "Athletics": "40900",
    "Cincinnati": "17140", "Kansas City": "28140", "Cleveland": "17410",
    "Milwaukee": "33340", "Detroit": "19820",
}

def metro(club):
    if club == "Toronto":
        return CEN["toronto_cma_2021"]
    code = CBSA[club]
    return next(m["pop2024"] for m in CEN["msas"] if m["cbsa"] == code)

clubs = sorted(PAY["teams"])
pay = {c: PAY["teams"][c][0] for c in clubs}
pay24 = {c: PAY["teams"][c][1] for c in clubs}
pop = {c: metro(c) for c in clubs}

def ols(xs, ys):
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs); sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    syy = sum((y - my) ** 2 for y in ys)
    b = sxy / sxx; a = my - b * mx
    return a, b, sxy * sxy / (sxx * syy)

def median(v):
    v = sorted(v); n = len(v)
    return (v[n // 2 - 1] + v[n // 2]) / 2 if n % 2 == 0 else v[n // 2]

def run():
    X = [pop[c] / 1e6 for c in clubs]; Y = [pay[c] / 1e6 for c in clubs]
    a_raw, b_raw, r2_raw = ols(X, Y)
    lx = [math.log(x) for x in X]; ly = [math.log(y) for y in Y]
    a_log, b_log, r2_log = ols(lx, ly)

    # bootstrap clubs
    rng = random.Random(19); bs = []; r2s = []
    for _ in range(4000):
        idx = [rng.randrange(30) for _ in range(30)]
        if len({lx[i] for i in idx}) < 3: continue
        _, b, r2 = ols([lx[i] for i in idx], [ly[i] for i in idx]); bs.append(b); r2s.append(r2)
    boot_lines = []
    rng2 = random.Random(19)
    for _ in range(4000):
        idx = [rng2.randrange(30) for _ in range(30)]
        if len({lx[i] for i in idx}) < 3: continue
        a, b, _ = ols([lx[i] for i in idx], [ly[i] for i in idx]); boot_lines.append((a, b))
    bs.sort(); r2s.sort()
    ny = [i for i, c in enumerate(clubs) if c.startswith("N.Y.")]
    def ny_share(v):
        m_ = sum(v) / len(v); tot = sum((x - m_) ** 2 for x in v)
        return sum((v[i] - m_) ** 2 for i in ny) / tot
    def drop_ny(a_, b_):
        keep = [i for i in range(30) if i not in ny]
        return [a_[i] for i in keep], [b_[i] for i in keep]
    q = lambda v, p: v[int(p * (len(v) - 1))]

    # residual: % above/below what the metro predicts
    gap = {c: math.exp(ly[i] - (a_log + b_log * lx[i])) - 1 for i, c in enumerate(clubs)}
    # raw-scale residuals: how much of the raw fit's error is the four biggest metros?
    raw_res = {c: Y[i] - (a_raw + b_raw * X[i]) for i, c in enumerate(clubs)}

    med_pay = median(Y); mean_pay = sum(Y) / 30; med_pop = median(X)

    def cap_sim(cap, allow):
        over = []; shed = 0.0
        for i, c in enumerate(clubs):
            cc = cap * (X[i] / med_pop) ** (b_log * allow)
            if Y[i] > cc: over.append(c); shed += Y[i] - cc
        return over, shed

    flat_over, flat_shed = cap_sim(med_pay, 0)
    full_over, full_shed = cap_sim(med_pay, 1)
    mets_cap_full = med_pay * (pop["N.Y. Mets"] / 1e6 / med_pop) ** b_log
    sd_cap_full = med_pay * (pop["San Diego"] / 1e6 / med_pop) ** b_log

    return {
        "n_clubs": 30,
        "median_payroll_m": med_pay, "mean_payroll_m": mean_pay,
        "total_payroll_b": sum(Y) / 1000,
        "median_metro_m": med_pop,
        "r2_raw": r2_raw, "r2_raw_pct": 100 * r2_raw,
        "r2_log": r2_log, "r2_log_pct": 100 * r2_log,
        "r2_log_lo_pct": 100 * q(r2s, .025), "r2_log_hi_pct": 100 * q(r2s, .975),
        "elasticity": b_log, "elasticity_lo": q(bs, .025), "elasticity_hi": q(bs, .975),
        "doubling_pct": 100 * (2 ** b_log - 1),
        "doubling_lo_pct": 100 * (2 ** q(bs, .025) - 1), "doubling_hi_pct": 100 * (2 ** q(bs, .975) - 1),
        "raw_slope_per_million": b_raw,
        "gap_pct": {c: round(100 * g) for c, g in gap.items()},
        "n_above": sum(1 for g in gap.values() if g > 0),
        "ws_pay_m": pay["Chi. White Sox"] / 1e6, "cubs_pay_m": pay["Chicago Cubs"] / 1e6,
        "mets_pay_m": pay["N.Y. Mets"] / 1e6, "yanks_pay_m": pay["N.Y. Yankees"] / 1e6,
        "phi_pay_m": pay["Philadelphia"] / 1e6, "sd_pay_m": pay["San Diego"] / 1e6,
        "mia_pay_m": pay["Miami"] / 1e6, "dodgers_pay_m": pay["L.A. Dodgers"] / 1e6,
        "ny_metro_m": pop["N.Y. Mets"] / 1e6, "sd_metro_m": pop["San Diego"] / 1e6,
        "phi_metro_m": pop["Philadelphia"] / 1e6, "mia_metro_m": pop["Miami"] / 1e6,
        "mil_metro_m": pop["Milwaukee"] / 1e6,
        "ny_over_mil_metro": pop["N.Y. Mets"] / pop["Milwaukee"],
        "cap_flat_over": len(flat_over), "cap_flat_shed_m": flat_shed,
        "cap_full_over": len(full_over), "cap_full_shed_m": full_shed,
        "cap_full_mets_m": mets_cap_full, "cap_full_sd_m": sd_cap_full,
        "cap_flat_over_list": flat_over, "cap_full_over_list": full_over,
        "raw_res": {c: round(v) for c, v in raw_res.items()},
        "mil_pay_m": pay["Milwaukee"] / 1e6,
        "mets_over_mil_pay": pay["N.Y. Mets"] / pay["Milwaukee"],
        "ny_share_sxx_raw_pct": 100 * ny_share(X), "ny_share_sxx_log_pct": 100 * ny_share(lx),
        "r2_raw_noNY_pct": 100 * ols(*drop_ny(X, Y))[2],
        "r2_log_noNY_pct": 100 * ols(*drop_ny(lx, ly))[2],
        "boot_lines": boot_lines,
        "fit_log": [a_log, b_log], "fit_raw": [a_raw, b_raw],
        "X": dict(zip(clubs, X)), "Y": dict(zip(clubs, Y)),
    }

if __name__ == "__main__":
    r = run()
    if "--json" in sys.argv:
        print(json.dumps(r)); sys.exit()
    for k, v in r.items():
        if k not in ("X", "Y", "gap_pct", "raw_res"): print(f"{k:24} {v}")
    print(sorted(r["gap_pct"].items(), key=lambda t: -t[1]))
    print(sorted(r["raw_res"].items(), key=lambda t: -t[1]))
