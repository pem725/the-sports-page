#!/usr/bin/env python3
"""Receipt for What Repeats, Part 5: receivers (queue/220-what-repeats-receivers.html).

Recomputes from research/constructs/football/qb_wr/data/{rec,allpro}.csv (built
by qb_wr/0_build.py; 9_rec_reliab_judges.R is the original). Wide receivers
only. The getting-open skill's weight (-.11) comes from the R factor model and
is not recomputed here.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import estimators as est  # noqa: E402
from _pairs import norm, pairs, rows  # noqa: E402

f = lambda r, v: float(r[v]) if r[v] not in ("", "nan", "NA") else np.nan
wr = [r for r in rows("qb_wr/data/rec.csv") if r["pos"] == "WR" and int(r["year"]) <= 2025]
P = pairs(wr)
out = {"seasons": len(wr), "pairs": len(P)}
for v in ("drop", "td", "sep", "adot"):
    r = est.repeat_rate([f(a, v) for a, _ in P], [f(b, v) for _, b in P])
    out[f"{v}_r"], out[f"{v}_lo"], out[f"{v}_hi"] = r["r"], r["lo"], r["hi"]

tgt = np.array([f(r, "tgt") for r in wr]); td = np.array([f(r, "td") for r in wr])
out["league_td_per100"] = 100 * (td * tgt).sum() / tgt.sum()
ch = {int(r["year"]): r for r in wr if r["name"] == "Ja'Marr Chase"}
for y in (2023, 2024, 2025):
    out[f"chase_tgt_{y}"] = f(ch[y], "tgt"); out[f"chase_td_{y}"] = f(ch[y], "td") * f(ch[y], "tgt")
    out[f"chase_sep_{y}"] = f(ch[y], "sep")
out["chase_2024_td_per100"] = 100 * f(ch[2024], "td")
out["chase_gap"] = out["chase_2024_td_per100"] - out["league_td_per100"]
out["chase_2025_guess_per100"] = out["league_td_per100"] + out["td_r"] * out["chase_gap"]
out["chase_2025_guess_tds"] = out["chase_2025_guess_per100"] * out["chase_tgt_2025"] / 100

ap = {(int(r["year"]), norm(r["name"])) for r in rows("qb_wr/data/allpro.csv") if r["pos"] == "WR"}
lab = [(int(r["year"]), norm(r["name"])) in ap for r in wr]
out["allpro_found"] = int(sum(lab))
out["auc_yds_in100"] = 100 * est.auc([f(r, "yds") for r in wr], lab)
out["auc_sep_in100"] = 100 * est.auc([f(r, "sep") for r in wr], lab)
s = np.array([f(r, "sep") for r in wr]); a = np.array([f(r, "adot") for r in wr]); ok = ~(np.isnan(s) | np.isnan(a))
out["sep_adot_r"] = np.corrcoef(s[ok], a[ok])[0, 1]
print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
