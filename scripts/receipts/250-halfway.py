#!/usr/bin/env python3
"""Receipt for Issue #250 (halfway): every corrected number, recomputed.

Prints one JSON object; scripts/check_receipts.py compares it with each
data-claim in queue/250-halfway.html. Built on scripts/estimators.py, whose
methods scripts/known_answer.py proves on planted answers.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import estimators as est  # noqa: E402

out = {}

# Issue #26 -- the Mets after a 7-14 start, prior 83-79 (Beta(83, 79))
m = est.season_projection(83, 79, 7, 14)
out["mets_projected_wins"] = m["projected_wins"]          # 76.3
out["mets_printed_wrong"] = 162 * m["rate"]               # 79.7: the x162 slip
out["mets_low"], out["mets_high"] = m["final_interval"]   # 63, 89
out["mets_final_wins"] = 74                               # MLB standings, 2026 final

# Issue #1 -- Skenes: career 70 ER in 320 2/3 IP, then 5 ER in 2/3 IP on Opening Day
g = est.gamma_poisson(70 + 5, 320 + 2 / 3 + 2 / 3)
rng = np.random.default_rng(20261130)
N = 100_000
lam = rng.gamma(g["shape"], 1 / g["rate"], N)
er = np.full(N, 75.0); ip = np.full(N, 320 + 4 / 3)
done = np.zeros(N, dtype=int)
for start in range(1, 33):                                # one season of starts
    inn = np.clip(rng.normal(6.5, 1.2, N), 1, 9)
    er += rng.poisson(lam * inn); ip += inn
    done[(done == 0) & (9 * er / ip <= 1.97)] = start
out["skenes_recover_pct"] = 100 * (done > 0).mean()      # about 34

# Issue #24 -- the Mets vs the S&P 500 table [[1, 2], [9, 1]]
t = est.phi_test(1, 2, 9, 1)
out["spurious_phi"] = t["phi"]                            # -0.57
out["spurious_p_exact"] = t["p_exact"]                    # 0.11
out["spurious_days"] = 1 + 2 + 9 + 1                      # 13 days in the table
out["spurious_min_expected"] = t["min_expected"]          # 0.69: a cell expecting under one day
# Best of six unrelated teams, all against the SAME market days (16 trading days,
# up on 10 of the Mets' 13). Teams played 12 or 13 of them: three of each here.
# The answer swings with that one day (about 16 in 100 at 13, 23 at 12, the 23 the
# Deeper Dive printed), which is the small-sample lesson itself; the piece says
# "about one in five" and is held to the nearest 10 by data-round.
rng = np.random.default_rng(250)
S = 40_000
up = rng.random((S, 16)) < 10 / 13
best = np.zeros(S)
for team in range(6):
    days = up[:, :12 if team < 3 else 13]
    win = rng.random(days.shape) < 0.5
    a_ = (win & days).sum(1); b_ = (win & ~days).sum(1); c_ = (~win & days).sum(1); d_ = (~win & ~days).sum(1)
    den = np.sqrt((a_ + b_) * (c_ + d_) * (a_ + c_) * (b_ + d_))
    phi = np.where(den > 0, (a_ * d_ - b_ * c_) / np.where(den > 0, den, 1), 0.0)
    best = np.maximum(best, np.abs(phi))
out["spurious_best6_pct"] = 100 * (best >= 0.57).mean()

# Issue #32 -- batting average "stabilizes" at 910 AB at reliability 0.7
out["ba_n70"] = 910
out["ba_n_half"] = 910 * 0.3 / 0.7                        # about 390

print(json.dumps(out))
