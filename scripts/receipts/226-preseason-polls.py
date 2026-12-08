#!/usr/bin/env python3
"""Receipt for queue/226-preseason-polls.html (what the preseason top 25 knows).

Reads only data/cfb-preseason-final-polls.json (scripts/fetch_preseason_polls.py:
the AP preseason and final polls, CFBD checked against Wikipedia). Seasons 1998-2025
without 2020, when the preseason poll held Big Ten and Pac-12 teams that then
postponed. The final AP No. 1 stands for the champion (in 2003 the AP's was USC).
Intervals: 95%, bootstrap over seasons (2,000 draws, fixed seed), because teams in
one season share one poll and are not independent.
Prints one JSON object of every printed estimate.
"""
import json
import math
import pathlib
import random

REPO = pathlib.Path(__file__).resolve().parents[2]
D = json.loads((REPO / "data/cfb-preseason-final-polls.json").read_text())
Y = [str(y) for y in range(1998, 2026) if y != 2020]


def rank(lst, t):
    return lst.index(t) + 1 if t in lst else None


def pairs(pred, truth):
    """Pairs from pred's order that truth keeps in order; unranked = tied for 26th."""
    c = t = 0
    for i in range(len(pred)):
        for j in range(i + 1, len(pred)):
            a, b = rank(truth, pred[i]) or 26, rank(truth, pred[j]) or 26
            t += 1
            c += 1 if a < b else .5 if a == b else 0
    return c, t


def per_season():
    out = {}
    for y in Y:
        pre, end = D[y]["preseason"], D[y]["end"]
        tiers = [sum(t in end for t in pre[a:a + 5]) for a in range(0, 25, 5)]
        out[y] = dict(surv=len(set(pre) & set(end)), tiers=tiers, pairs=pairs(pre, end))
    return out


S = per_season()


def boot(stat, n=2000):
    rng = random.Random(226)
    vals = sorted(stat([rng.choice(Y) for _ in Y]) for _ in range(n))
    return vals[int(.025 * n)], vals[int(.975 * n) - 1]


surv = lambda ys: sum(S[y]["surv"] for y in ys) / len(ys)
tier = lambda k: (lambda ys: 100 * sum(S[y]["tiers"][k] for y in ys) / (5 * len(ys)))
pr = lambda ys: 100 * sum(S[y]["pairs"][0] for y in ys) / sum(S[y]["pairs"][1] for y in ys)

out = dict(seasons=len(Y))
out["surv"] = surv(Y)
out["surv_lo"], out["surv_hi"] = boot(surv)
out["gone"] = 25 - out["surv"]
out["surv_per100"] = 4 * out["surv"]
out["surv_min"] = min(S[y]["surv"] for y in Y)
out["surv_max"] = max(S[y]["surv"] for y in Y)
out["surv_min_year"] = int(min(Y, key=lambda y: S[y]["surv"]))
out["surv_max_year"] = int(max(Y, key=lambda y: S[y]["surv"]))
for k, name in enumerate(["t1", "t2", "t3", "t4", "t5"]):
    out[name] = tier(k)(Y)
    out[name + "_n"] = sum(S[y]["tiers"][k] for y in Y)
    out[name + "_lo"], out[name + "_hi"] = boot(tier(k))
out["tier_of"] = 5 * len(Y)
out["tier_step"] = (out["t1"] - out["t5"]) / 4   # per 100, per group of five
out["pairs"] = pr(Y)
out["pairs_lo"], out["pairs_hi"] = boot(pr)

# the preseason No. 1, and where champions started
p1 = [rank(D[y]["end"], D[y]["preseason"][0]) for y in Y]
out["pre1_first"] = sum(r == 1 for r in p1)
out["pre1_second"] = sum(r == 2 for r in p1)
out["pre1_top5"] = sum(r is not None and r <= 5 for r in p1)
out["pre1_out"] = sum(r is None for r in p1)
champ = [rank(D[y]["preseason"], D[y]["end"][0]) for y in Y]
out["champ_top5"] = sum(r is not None and r <= 5 for r in champ)
out["champ_6_25"] = sum(r is not None and r > 5 for r in champ)
out["champ_unranked"] = sum(r is None for r in champ)
out["champ_pre1"] = sum(r == 1 for r in champ)
out["champ_pre2"] = sum(r == 2 for r in champ)
# titles split between the preseason No. 1 and No. 2: how often does a fair coin split
# that many titles at least this unevenly, either way?
k, n = out["champ_pre1"], out["champ_pre1"] + out["champ_pre2"]
tail = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
out["split_titles"] = n
out["split_per100"] = 100 * min(1, 2 * tail)
out["auburn_2010"] = rank(D["2010"]["preseason"], "Auburn")
out["indiana_2025"] = rank(D["2025"]["preseason"], "Indiana")
out["lowest_champ"] = max(r for r in champ if r)

# a memory? preseason teams that were in last January's final poll, and whose order wins
mem, c1, t1, c2, t2 = [], 0, 0, 0, 0
for y in Y:
    prev = str(int(y) - 1)
    if prev not in D or prev == "2020":
        continue
    last = D[prev]["end"]
    mem.append(len(set(D[y]["preseason"]) & set(last)))
    both = [t for t in D[y]["preseason"] if t in last]
    a, b = pairs(both, D[y]["end"]); c1 += a; t1 += b
    a, b = pairs(sorted(both, key=last.index), D[y]["end"]); c2 += a; t2 += b
out["memory_seasons"] = len(mem)
out["memory"] = sum(mem) / len(mem)
out["order_poll"] = 100 * c1 / t1
out["order_last"] = 100 * c2 / t2

# 2026 so far: the preseason poll against the latest poll (not a final)
p, e = D["2026"]["preseason"], D["2026"]["end"]
out["w26_week"] = D["2026"]["end_week"]
out["osu_now"] = rank(e, "Ohio State")
out["oregon_now"] = rank(e, "Oregon")
out["uga_pre"], out["uga_now"] = rank(p, "Georgia"), rank(e, "Georgia")
out["wake_now"] = rank(e, "Wake Forest")
out["wake_pre_ranked"] = int("Wake Forest" in p)
out["surv_2026"] = len(set(p) & set(e))
print(json.dumps(out))
