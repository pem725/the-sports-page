#!/usr/bin/env python3
"""Receipt for What Repeats, Part 2: quarterbacks (queue/217-what-repeats-quarterbacks.html).

Recomputes from research/constructs/football/qb_wr/data/{qb,allpro}.csv
(built by qb_wr/0_build.py; the R in 3_qb_reliab.R and 5_qb_judges.R is the
original). Repeat rates and AUCs come from scripts/estimators.py.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import estimators as est  # noqa: E402
from _pairs import norm, pairs, rows  # noqa: E402

qb = [r for r in rows("qb_wr/data/qb.csv") if int(r["year"]) <= 2025]
P = pairs(qb)
out = {"seasons": len(qb), "pairs": len(P)}
for v in ("int", "scr", "td"):
    r = est.repeat_rate([float(a[v]) for a, _ in P], [float(b[v]) for _, b in P])
    out[f"{v}_r"], out[f"{v}_lo"], out[f"{v}_hi"] = r["r"], r["lo"], r["hi"]
# Accuracy and moving the chains are factor scores (qb_scored.csv, from the R model).
sc = [r for r in rows("qb_wr/data/qb_scored.csv") if int(r["year"]) <= 2025]
PS = pairs(sc)
for v in ("accuracy", "chains"):
    out[f"{v}_r"] = est.repeat_rate([float(a[v]) for a, _ in PS], [float(b[v]) for _, b in PS])["r"]
out["acc_chains_r"] = (out["accuracy_r"] + out["chains_r"]) / 2

att = np.array([float(r["att"]) for r in qb]); ints = np.array([float(r["int"]) for r in qb])
out["league_int_per100"] = 100 * (ints * att).sum() / att.sum()

allen = {int(r["year"]): r for r in qb if r["name"] == "Josh Allen"}
out["allen_2023_per100"] = 100 * float(allen[2023]["int"])
out["allen_2024_per100"] = 100 * float(allen[2024]["int"])
gap = out["allen_2023_per100"] - out["league_int_per100"]
out["allen_gap"] = gap
out["allen_2024_guess"] = out["league_int_per100"] + out["int_r"] * gap

ap = {(int(r["year"]), norm(r["name"])) for r in rows("qb_wr/data/allpro.csv") if r["pos"] == "QB"}
lab = [(int(r["year"]), norm(r["name"])) in ap for r in qb]
out["allpro_found"] = int(sum(lab))
out["fewer_int_in100"] = 100 * (1 - est.auc([float(r["int"]) for r in qb], lab))

print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
