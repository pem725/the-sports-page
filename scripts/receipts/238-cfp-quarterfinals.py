#!/usr/bin/env python3
"""Receipt for queue/238-cfp-quarterfinals.html (four quarterfinals, counted).

Reads only committed data:
  research/cfp-quarterfinals/inputs.json  lines and scores (research/cfp-quarterfinals/freeze.py)
  data/cfp-2026-inputs.json               the frozen Dec. 8 ratings behind Issue #257 (scripts/cfp_paths.py)
Prints one JSON object of every printed estimate.
"""
import itertools, json, math, pathlib, sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import cfp_paths as C  # noqa: E402

I = json.loads((REPO / "research/cfp-quarterfinals/inputs.json").read_text())
F = json.loads((REPO / "data/cfp-2026-inputs.json").read_text())
M = C.models(F)

def imp(o): return 100 / (o + 100) if o > 0 else -o / (-o + 100)
def fair(a_ml, b_ml):                      # chance for side a, the house's margin removed
    a, b = imp(a_ml), imp(b_ml); return a / (a + b)
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d

NAME = {"Utah": "Utah", "Notre Dame": "Notre Dame", "Georgia": "Georgia", "Wake Forest": "Wake Forest",
        "Miami": "Miami", "Iowa": "Iowa", "BYU": "BYU", "Texas": "Texas"}
key = lambda t: t.replace(" ", "")  # noqa: E731
out = {}

# 1. the four games: the crowd, and our frozen ratings
dogs, byes_crowd, byes_sp = [], 0.0, 0.0
for g in I["quarterfinals_2026"]:
    b, o = g["bye"], g["opp"]
    pb = fair(g["bye_ml"], g["opp_ml"])
    sp = M["sp"](b, o); yp = M["ypp"](b, o)
    out[f"crowd_{key(b)}"] = 100 * pb; out[f"crowd_{key(o)}"] = 100 * (1 - pb)
    out[f"sp_{key(b)}"] = 100 * sp;    out[f"sp_{key(o)}"] = 100 * (1 - sp)
    out[f"ypp_{key(b)}"] = 100 * yp;   out[f"ypp_{key(o)}"] = 100 * (1 - yp)
    out[f"gap_{key(b)}"] = 100 * abs(pb - sp)
    dogs.append(min(pb, 1 - pb)); byes_crowd += pb; byes_sp += sp
out["exp_upsets"] = sum(dogs)
pr_none = math.prod(1 - d for d in dogs)
out["p_any_upset"] = 100 * (1 - pr_none)
out["p_no_upset"] = 100 * pr_none
coin = min(dogs, key=lambda d: abs(d - 0.5))
out["p_any_upset_no_coin"] = 100 * (1 - pr_none / (1 - coin))
# exact count distribution
dist = [0.0] * 5
for bits in itertools.product((0, 1), repeat=4):
    p = math.prod(d if x else 1 - d for d, x in zip(dogs, bits)); dist[sum(bits)] += p
out.update({f"p_upsets_{k}": 100 * v for k, v in enumerate(dist)})
out["p_two_plus"] = 100 * sum(dist[2:])
out["p_three_plus"] = 100 * sum(dist[3:])
out["bye_exp_crowd"] = byes_crowd; out["bye_exp_sp"] = byes_sp
pb_now = [fair(g["bye_ml"], g["opp_ml"]) for g in I["quarterfinals_2026"]]
out["bye_now_le1"] = 100 * sum(math.prod(p if x else 1 - p for p, x in zip(pb_now, bits))
                               for bits in itertools.product((0, 1), repeat=4) if sum(bits) <= 1)

# 2. is the crowd's chance honest? this season's FBS games, by the favorite's chance
bands = [(50, 60), (60, 70), (70, 80), (80, 90), (90, 101)]
for lo, hi in bands:
    k = n = 0; ps = []
    for g in I["season_2026"]:
        if g["hs"] == g["as_"]: continue
        ph = fair(g["hml"], g["aml"]); pf = max(ph, 1 - ph)
        if not (lo <= 100 * pf < hi): continue
        fav_home = ph >= 0.5; n += 1; ps.append(pf)
        k += (g["hs"] > g["as_"]) == fav_home
    a, b = wilson(k, n)
    out[f"band{lo}_n"], out[f"band{lo}_won"] = n, k
    out[f"band{lo}_pct"], out[f"band{lo}_lo"], out[f"band{lo}_hi"] = 100 * k / n, 100 * a, 100 * b
    out[f"band{lo}_said"] = 100 * sum(ps) / n
out["season_games"] = sum(out[f"band{lo}_n"] for lo, _ in bands)

# 3. the layoff: the eight bye games of 2024-25 and 2025-26
P = I["bye_games_2024_2025"]
pb = [fair(g["bye_ml"], g["opp_ml"]) for g in P]
won = sum(g["bye_pts"] > g["opp_pts"] for g in P)
out["bye_n"], out["bye_won"], out["bye_expected"] = len(P), won, sum(pb)
pk = 0.0
for bits in itertools.product((0, 1), repeat=len(P)):
    if sum(bits) <= won: pk += math.prod(p if x else 1 - p for p, x in zip(pb, bits))
out["bye_p_this_bad"] = 100 * pk
print(json.dumps(out))
