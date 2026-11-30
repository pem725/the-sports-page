#!/usr/bin/env python3
"""Receipt for "One Tool Would Have Cost Us 83 of Our 207 Answers" (queue/222-one-tool.html).

Recounts the coding in research/one-tool/codes/ the way 1_tally.py and
4_ev_sensitivity.py do: four primary coders (A-D), a reliability coder (E) on a
random 52, and two "expected value" coders on the 63 first coded could-not-ask.
The two reruns on NFL team-games (2_reruns.R, nflverse) are not recomputed here.
"""
import collections
import glob
import json
import math
import pathlib

H = pathlib.Path(__file__).resolve().parents[2] / "research" / "one-tool" / "codes"
load = lambda p: {str(o["issue"]): o for o in (json.loads(l) for l in open(p) if l.strip())}
prim = {}
for f in sorted(glob.glob(str(H / "coder[ABCD].jsonl"))):
    prim.update(load(f))
rel = load(H / "coderE.jsonl"); E1 = load(H / "ev_coder1.jsonl"); E2 = load(H / "ev_coder2.jsonl")
lost = lambda v: v in ("CHANGED", "CANNOT-ASK")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def kappa(pairs):
    N = len(pairs); cats = sorted({x for p in pairs for x in p}); po = sum(a == b for a, b in pairs) / N
    pe = sum((sum(a == c for a, _ in pairs) / N) * (sum(b == c for _, b in pairs) / N) for c in cats)
    return 100 * po, (po - pe) / (1 - pe)


n = len(prim)
ev_lost = lambda i: lost(E1[i]["verdict"]) and lost(E2[i]["verdict"])     # conservative: both say lost
final_lost = {i: (ev_lost(i) if i in E1 else lost(o["verdict"])) for i, o in prim.items()}
out = {"issues": n, "ev_issues": len(E1)}
out["lost_ev"] = sum(final_lost.values()); out["lost_ev_lo"], out["lost_ev_hi"] = wilson(out["lost_ev"], n)
out["lost_ev_per100"] = 100 * out["lost_ev"] / n
out["lost_ev_either"] = sum(lost(o["verdict"]) for i, o in prim.items() if i not in E1) + \
    sum(lost(E1[i]["verdict"]) or lost(E2[i]["verdict"]) for i in E1)
out["lost_strict"] = sum(lost(o["verdict"]) for o in prim.values())
out["lost_strict_lo"], out["lost_strict_hi"] = wilson(out["lost_strict"], n)
out["lost_strict_per100"] = 100 * out["lost_strict"] / n
same = lambda i, o: o["verdict"] == "SAME"
out["right_reason_low"] = sum(o["verdict"] == "SAME" for o in prim.values())
out["right_reason_high"] = sum(same(i, o) for i, o in prim.items() if i not in E1) + \
    sum(E1[i]["verdict"] == "SAME" or E2[i]["verdict"] == "SAME" for i in E1)
T = collections.defaultdict(lambda: [0, 0])
for i, o in prim.items():
    T[o["question_type"]][1] += 1; T[o["question_type"]][0] += final_lost[i]
for q, key in (("group-difference", "group"), ("causal", "causal"), ("measurement", "measurement")):
    out[f"{key}_lost"], out[f"{key}_n"] = T[q]
out["group_held"] = out["group_n"] - out["group_lost"]
out["null_not_absence"] = sum(o["failure_mode"] == "null-not-absence" for o in prim.values() if o["verdict"] != "SAME")
both = [i for i in rel if i in prim]
surv = lambda v: v in ("SAME", "SAME-WRONG-REASON")
out["rel_n"] = len(both)
out["rel_agree"], out["rel_kappa"] = kappa([(prim[i]["verdict"], rel[i]["verdict"]) for i in both])
out["rel_surv_agree"], out["rel_surv_kappa"] = kappa([(surv(prim[i]["verdict"]), surv(rel[i]["verdict"])) for i in both])
ids = sorted(E1, key=int)
out["ev_agree"], out["ev_kappa"] = kappa([(E1[i]["verdict"], E2[i]["verdict"]) for i in ids])
agree = collections.Counter(E1[i]["verdict"] for i in ids if E1[i]["verdict"] == E2[i]["verdict"])
out["ev_false_certainty"] = agree["SAME-WRONG-REASON"]; out["ev_still_cannot"] = agree["CANNOT-ASK"]
print(json.dumps({k: round(float(v), 6) for k, v in out.items()}))
