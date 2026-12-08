#!/usr/bin/env python3
"""Receipt for queue/227-bye-curse.html (the playoff bye "curse", read as a Bayesian update).

Reads only committed data:
  data/cfp-bye-games.json       the 8 games college playoff bye teams have played (CFBD)
  data/nfl/nflverse-games.csv   NFL divisional games 1999-2025 (bye team = home, 12+ days rest)
A spread becomes a chance through a normal curve: sd 16.5 points for college, 13.5 for
the NFL (the house conversion, as on What to Watch). "Beat the line by" = final margin
minus the margin the spread expected. Prints one JSON object of every printed estimate.
"""
import csv
import json
import math
import pathlib
import statistics as S
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import estimators as est  # noqa: E402

Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731
CFB_SD, NFL_SD = 16.5, 13.5

cfp = json.loads((REPO / "data/cfp-bye-games.json").read_text())
out = {"cfp_n": len(cfp), "cfp_wins": sum(g["points"] > g["allowed"] for g in cfp)}
for g in cfp:
    g["p"] = Phi(-g["spread"] / CFB_SD)            # spread < 0: bye team favored
    g["resid"] = (g["points"] - g["allowed"]) + g["spread"]
    k = g["team"].split()[0].upper() + str(g["season"])[2:]
    out[f"p_{k}"] = 100 * g["p"]
out["cfp_exp"] = sum(g["p"] for g in cfp)
for y in (2024, 2025):
    s = [g for g in cfp if g["season"] == y]
    out[f"exp_{y}"] = sum(g["p"] for g in s)
    out[f"wins_{y}"] = sum(g["points"] > g["allowed"] for g in s)
    out[f"fav_{y}"] = sum(g["spread"] < 0 for g in s)
out["p_le1"] = 100 * est.wins_at_most([g["p"] for g in cfp], 1)
out["p_zero_2024"] = 100 * est.wins_at_most([g["p"] for g in cfp if g["season"] == 2024], 0)
out["cfp_resid"] = S.mean(g["resid"] for g in cfp)
out["cfp_resid_wo_ind"] = S.mean(g["resid"] for g in cfp if g["team"] != "Indiana")
se = CFB_SD / math.sqrt(len(cfp))
out["cfp_se"] = se

# NFL: the same question with 96 games
nfl = []
for g in csv.DictReader(open(REPO / "data/nfl/nflverse-games.csv")):
    if g["game_type"] != "DIV" or not g["home_score"] or int(g["home_rest"] or 0) < 12:
        continue
    if int(g["season"]) > 2025:
        continue
    sp, m = float(g["spread_line"]), int(g["home_score"]) - int(g["away_score"])
    nfl.append((Phi(sp / NFL_SD), m > 0, m - sp))
out.update(nfl_n=len(nfl), nfl_wins=sum(w for _, w, _ in nfl), nfl_exp=sum(p for p, _, _ in nfl),
           nfl_resid=S.mean(r for *_, r in nfl))
nfl_se = NFL_SD / math.sqrt(len(nfl))

# Three readers, three starting beliefs about what a playoff bye does (points)
priors = {"nfl": (out["nfl_resid"], nfl_se),   # trusts the pros' 96 games
          "open": (0.0, 3.0),                 # no rust expected, but open to a field goal either way
          "curse": (-7.0, 3.0)}               # already sure: a bye costs a touchdown
for k, (m, s) in priors.items():
    r = est.normal_update(m, s, out["cfp_resid"], se)
    out[f"{k}_prior"], out[f"{k}_prior_sd"] = m, s
    out[f"{k}_post"], out[f"{k}_lo"], out[f"{k}_hi"] = r["mean"], r["lo"], r["hi"]
    out[f"{k}_wt"] = 100 * r["data_weight"]
# games needed before the games outweigh the open-minded prior
out["games_even"] = (CFB_SD / 3.0) ** 2
# what the open-minded posterior does to a 7-point favorite this year
out["fav7_line"] = 100 * Phi(7 / CFB_SD)
out["fav7_post"] = 100 * Phi((7 + out["open_post"]) / CFB_SD)
out["cfp_half"] = 1.96 * se                     # half-width of the 8 games' 95% range
for k in ("open_post", "nfl_lo", "open_lo", "curse_prior", "curse_post", "curse_lo", "curse_hi",
          "cfp_resid"):
    out[k + "_abs"] = abs(out[k])              # printed after a minus sign
print(json.dumps(out))
