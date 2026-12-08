#!/usr/bin/env python3
"""Every way the 12-team College Football Playoff can go: 2^11 = 2,048 brackets.

    python3 scripts/cfp_paths.py --freeze    # snapshot ratings + calibration -> data/cfp-2026-inputs.json
    python3 scripts/cfp_paths.py             # enumerate from the frozen snapshot, print a summary

Counting is the easy part (operations research: what CAN happen). Eleven games, two
outcomes each, so 2,048 complete brackets, 12 possible champions and 6 x 6 = 36
possible title games, because the two halves of the bracket never meet before the final.

Weighting them is the hard part (prediction: what WILL happen). Each game gets a
CONDITIONAL chance, P(A beats B | they meet), from a rating. A whole bracket's JOINT
chance is the product of its eleven conditional chances. A team's MARGINAL chance of
reaching a round is the sum of the joint chances of every bracket in which it does.

The ratings are fit to games already played, and a rating fit to the past is too sure
of itself. So --freeze measures how much each rating must be shrunk to predict games
it has NOT seen (walk forward, week by week) and stores that slope and the leftover
spread. Three models are kept: SP+ shrunk, adjusted yards per play shrunk, and yards per
play taken at face value (the in-sample fit), to show what overconfidence looks like.
"""
import argparse
import glob
import itertools
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
FROZEN = REPO / "data/cfp-2026-inputs.json"
SEEDS = ["Georgia", "Utah", "Notre Dame", "Wake Forest", "Texas", "Tennessee",
         "Miami", "BYU", "Indiana", "Texas Tech", "Iowa", "Boise State"]   # committee, 2026-12-06
HOME = 2.5     # first round on the higher seed's campus, points (house value)
Phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731


# ---------------------------------------------------------------- calibration (freeze)
def _rows():
    C = json.loads((REPO / "data/ypp-cfb-games.json").read_text())
    rows, names = [], {}
    for w, week in C["weeks"].items():
        for _, T in week:
            if len(T) != 2 or min(T[0][3], T[1][3]) == 0:
                continue
            for t in T:
                names[t[0]] = t[1]
            for a, b in ((0, 1), (1, 0)):
                h = 1 if T[a][2] == "home" else -1
                rows.append((int(w), T[a][0], T[b][0], h, T[a][3], T[a][4], T[a][5], T[b][5]))
    return rows, names


def _line(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    b = np.polyfit(x, y, 1)
    return {"n": len(x), "slope": float(b[0]), "sd": float((y - np.polyval(b, x)).std()),
            "r": float(np.corrcoef(x, y)[0, 1]), "right": int(((x > 0) == (y > 0)).sum())}


def freeze():
    from ypp_ratings import fit
    rows, names = _rows()
    many = {r[1] for r in rows if sum(q[1] == r[1] for q in rows) >= 8}   # FBS-ish: 8+ games
    use = lambda r: r[1] < r[2] and r[1] in many and r[2] in many and r[6] != r[7]  # noqa: E731
    mu, o, d, h = fit(rows)
    net = lambda t: o[t] - d[t]  # noqa: E731
    ins = [(net(r[1]) - net(r[2]) + 2 * h * r[3], r[6] - r[7]) for r in rows if use(r)]
    oos, last = [], max(r[0] for r in rows)
    for k in range(4, last):
        _, ok, dk, hk = fit([r for r in rows if r[0] <= k])
        oos += [((ok[r[1]] - dk[r[1]]) - (ok[r[2]] - dk[r[2]]) + 2 * hk * r[3], r[6] - r[7])
                for r in rows if r[0] == k + 1 and use(r) and r[1] in ok and r[2] in ok]
    sp_oos = []
    for f in sorted(glob.glob(str(REPO / "data/rating-snapshots/2026-w*.json"))):
        s = json.loads(pathlib.Path(f).read_text())
        sp = s["sp"]
        sp_oos += [(sp[names[r[1]]] - sp[names[r[2]]] + HOME * r[3], r[6] - r[7]) for r in rows
                   if r[0] == s["predicts_week"] and use(r) and names[r[1]] in sp and names[r[2]] in sp]
    byname = {v: k for k, v in names.items()}
    spnow = {t["team"]: t["sp"] for t in json.loads((REPO / "data/cfb-odds.json").read_text())["teams"]}
    out = {"frozen": json.loads((REPO / "data/cfb-odds.json").read_text())["generated"],
           "through_week": last, "ypp_home": h,
           "teams": {t: {"sp": spnow[t], "ypp_net": net(byname[t])} for t in SEEDS},
           "calib": {"ypp_in": _line(*zip(*ins)), "ypp_out": _line(*zip(*oos)), "sp_out": _line(*zip(*sp_oos))}}
    FROZEN.write_text(json.dumps(out, indent=1) + "\n")
    return out


def freeze_records():
    """Add the standings ladder (record, schedule, margin, SRS) to the frozen snapshot,
    calibrated on 2005-2025 bowls. Leaves the SP+ and yards-per-play entries untouched."""
    import cfb_record_ratings as R
    F = json.loads(FROZEN.read_text())
    games = [g for g in R._games("regular") if g["season"] == 2026]
    r26, h = R.season_ratings(games)
    F["records"] = {"home_2026": h, "calib": R.calibrate(),
                    "teams": {t: {k: r26[t][k] for k in ("wp", "sos", "mov", "srs")} for t in SEEDS}}
    FROZEN.write_text(json.dumps(F, indent=1) + "\n")
    return F


# ---------------------------------------------------------------- the models
LADDER = ["coin", "record", "record_sos", "margin", "srs", "sp", "ypp", "ypp_naive"]


def models(F):
    T, C = F["teams"], F["calib"]
    def make(key, scale, sd):
        def p(a, b, home=0):     # P(a beats b); home = +1 when a is at home
            return Phi((scale * (T[a][key] - T[b][key]) + HOME * home) / sd)
        return p
    out = {"sp": make("sp", C["sp_out"]["slope"], C["sp_out"]["sd"]),
           "ypp": make("ypp_net", C["ypp_out"]["slope"], C["ypp_out"]["sd"]),
           "ypp_naive": make("ypp_net", C["ypp_in"]["slope"], C["ypp_in"]["sd"])}
    if "records" in F:
        RT, RC = F["records"]["teams"], F["records"]["calib"]
        out["coin"] = lambda a, b, home=0: 0.5          # counting only: every game a coin
        def lin(m):
            c = RC[m]
            def p(a, b, home=0):
                gap = sum(w * (RT[a][f] - RT[b][f]) for w, f in zip(c["coef"], c["feats"]))
                return Phi((gap + HOME * home) / c["sd"])
            return p
        for m in ("record", "record_sos", "margin", "srs"):
            out[m] = lin(m)
    return out


# ---------------------------------------------------------------- the bracket
def enumerate_brackets(p):
    """Yield (joint probability, [winner of each of the 11 games], champion, finalists)."""
    s = {i + 1: t for i, t in enumerate(SEEDS)}
    r1 = [(5, 12), (6, 11), (7, 10), (8, 9)]
    for bits in itertools.product((0, 1), repeat=11):
        prob, w = 1.0, []
        def play(a, b, bit, home=0):
            nonlocal prob
            pa = p(a, b, home)
            prob *= pa if bit == 0 else 1 - pa
            win = a if bit == 0 else b
            w.append(win)
            return win
        f = {hi: play(s[hi], s[lo], bits[i], home=1) for i, (hi, lo) in enumerate(r1)}
        q1 = play(s[1], f[8], bits[4]); q4 = play(s[4], f[5], bits[5])
        q3 = play(s[3], f[6], bits[6]); q2 = play(s[2], f[7], bits[7])
        top = play(q1, q4, bits[8]); bot = play(q2, q3, bits[9])
        champ = play(top, bot, bits[10])
        yield prob, w, champ, (top, bot)


def summarize(p):
    reach = {t: [0.0] * 4 for t in SEEDS}          # quarterfinal, semifinal, final, champion
    finals, champs, joints = {}, {t: 0.0 for t in SEEDS}, []
    for prob, w, champ, (top, bot) in enumerate_brackets(p):
        joints.append(prob)
        qf = set(SEEDS[:4]) | set(w[:4]); sf = set(w[4:8]); fi = {top, bot}
        for t in qf: reach[t][0] += prob
        for t in sf: reach[t][1] += prob
        for t in fi: reach[t][2] += prob
        reach[champ][3] += prob
        champs[champ] += prob
        finals[(top, bot)] = finals.get((top, bot), 0) + prob
    j = np.sort(np.array(joints))[::-1]
    cum = np.cumsum(j)
    return {"reach": reach, "finals": finals, "champs": champs, "n_brackets": len(joints),
            "best_bracket": float(j[0]), "median_bracket": float(np.median(j)), "worst_bracket": float(j[-1]),
            "brackets_for_half": int(np.searchsorted(cum, 0.5) + 1),
            "brackets_for_90": int(np.searchsorted(cum, 0.9) + 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--freeze-records", action="store_true")
    a = ap.parse_args()
    F = freeze() if a.freeze else json.loads(FROZEN.read_text())
    if a.freeze_records:
        F = freeze_records()
    print(json.dumps(F["calib"], indent=1))
    M = models(F)
    for name in [m for m in LADDER if m in M]:
        p = M[name]
        S = summarize(p)
        fin = sorted(S["finals"].items(), key=lambda kv: -kv[1])
        print(f"\n== {name}: {S['n_brackets']} brackets; best {S['best_bracket']:.4f}; "
              f"{S['brackets_for_half']} for half, {S['brackets_for_90']} for 90%")
        print("  champions:", ", ".join(f"{t} {100*v:.1f}" for t, v in sorted(S["champs"].items(), key=lambda kv: -kv[1])))
        print("  title games:", "; ".join(f"{a}-{b} {100*v:.1f}" for (a, b), v in fin[:10]))


if __name__ == "__main__":
    main()
