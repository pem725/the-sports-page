#!/usr/bin/env python3
"""Receipt for queue/229-lockout-clocks.html (the lockout as three clocks).

Reads only committed data in data/lockout/ through the analysis modules in
research/lockout/: the 1994-95 strike against the NBA (fan_clock, did_attendance),
MLB career lengths (career_clock) and the off-season lockout forecast (lockout_model).
Prints one JSON object of every printed estimate.
"""
import importlib.util
import json
import math
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "research/lockout" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


F, D, C, M = (load(n) for n in ("fan_clock", "did_attendance", "career_clock", "lockout_model"))
S = C.S

out = {}
# league-wide attendance per game, MLB Stats API
out["att_1994"] = D.mlb_pg[1994]
out["att_1995"] = D.mlb_pg[1995]
out["mlb_drop_pct"] = 100 * (1 - D.mlb_pg[1995] / D.mlb_pg[1994])
out["nba_rise_pct"] = 100 * (math.exp(F.out["nba_index"][1995] / 100) - 1)
# the strike's effect: baseball's crowd against the basketball comparison
out["effect_pct"] = 100 * (1 - math.exp(F.out["first_gap"] / 100))
out["gap_1995"] = -F.out["first_gap"]
out["placebo_sd"] = D.sd
out["strike_sds"] = abs(D.out["strike_in_sds"])
out["back_by_1998_pct"] = 100 * F.out["share_back_by_1998"]
out["fast_half_life"] = F.out["fast_half_life"]
out["resid_pct"] = 100 * (1 - math.exp(F.out["residual_1999_2006"] / 100))
out["gap_2002_pct"] = 100 * (1 - math.exp(F.out["gap"][2002] / 100))
out["gap_2007_pct"] = 100 * (1 - math.exp(F.out["gap"][2007] / 100))
# players
p94 = [v for v in S.values() if 1994 in v]
out["players_1994"] = len(p94)
out["still_2007"] = sum(1 for v in p94 if any(s >= 2007 for s in v))
out["still_2007_pct"] = 100 * out["still_2007"] / len(p94)
out["gone_2007_pct"] = 100 - out["still_2007_pct"]
out["career_n"] = C.out["n"]
out["career_median"] = C.out["median"]
out["career_le12_pct"] = 100 * C.out["share_le"][12]
out["first3_2025_pct"] = 100 * C.out["share_first3_2025"]
# lockouts
out["n_lockouts"] = M.out["n_lockouts"]
out["n_lost"] = sum(y for y, _ in M.out["leagues"].values())
out["mlb_lockouts"] = M.out["leagues"]["MLB"][1]
out["mlb_lost"] = M.out["leagues"]["MLB"][0]
out["nhl_lockouts"] = M.out["leagues"]["NHL"][1]
out["nhl_lost"] = M.out["leagues"]["NHL"][0]
out["p_mlb"] = 100 * M.out["mlb_posterior"]
out["p_pooled"] = 100 * M.out["pooled_rate"]
out["days_to_opening"] = M.out["days_to_opening"]
out["n_outlasted"] = M.out["outlasted"]
print(json.dumps(out))
