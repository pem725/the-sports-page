#!/usr/bin/env python3
"""Do bowl games go off script? Three tests of the 'motivation' story, 2013-2025.

The crowd's point spread is the prior: it says how much each team should win by.
Motivation (and players skipping the game) would show up as the gap between the
final margin and that prior. Data: CFBD closing lines (consensus, else median of
providers), FBS vs FBS only. CFBD carries no lines before 2013.

T1  Is the prior worse at bowls than at regular-season games?  (spread of misses)
T2  Do 'fallen' teams -- preseason AP top 10, playing a bowl outside the playoff --
    fall short of the prior?                                     (mean miss)
T3  Do bowl favorites fall short of the prior more than regular-season favorites?

Intervals: bootstrap over games (games are the unit), 4,000 draws, seed 19.
Playoff games: by note where CFBD has one (2024-25); for 2014-2023 the title game is
each season's last game and each finalist's previous postseason game is its semifinal.

Usage: python3 research/bowls/motivation.py [--json]
"""
import json, math, random, statistics, sys, pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / "data"
random.seed(19)
B = 4000


def load():
    fbs_post = {(g["season"], g["home"], g["away"]): g for g in json.load(open(D / "cfb-postseason-games.json")) if g["fbs"]}
    fbs_teams = defaultdict(set)
    for g in json.load(open(D / "cfb-regular-games.json")):
        if g.get("hc") == "fbs": fbs_teams[g["season"]].add(g["home"])
        if g.get("ac") == "fbs": fbs_teams[g["season"]].add(g["away"])
    bowls = []
    for r in json.load(open(D / "bowls/bowl-lines-2005-2025.json")):
        k = (r["season"], r["home"], r["away"])
        if k not in fbs_post or r["hp"] is None: continue
        r = dict(r, notes=fbs_post[k]["notes"]); bowls.append(r)
    reg = [r for r in json.load(open(D / "bowls/regular-lines-2013-2025.json"))
           if r["hp"] is not None and r["home"] in fbs_teams[r["season"]] and r["away"] in fbs_teams[r["season"]]]
    return bowls, reg


def mark_playoff(bowls):
    by = defaultdict(list)
    for g in bowls: by[g["season"]].append(g)
    for s, gs in by.items():
        for g in gs: g["playoff"] = "Playoff" in (g["notes"] or "")
        if s < 2014 or s >= 2024: continue
        final = max(gs, key=lambda g: g["date"])
        final["playoff"] = True
        for t in (final["home"], final["away"]):
            prev = [g for g in gs if g is not final and t in (g["home"], g["away"]) and g["date"] < final["date"]]
            if prev: max(prev, key=lambda g: g["date"])["playoff"] = True
    return bowls


def miss(g):
    """Final home margin minus the prior's home margin."""
    return (g["hp"] - g["ap"]) - g["home_spread"]


def sd(xs): return statistics.pstdev(xs)


def boot(xs, f, b=B):
    vals = sorted(f([random.choice(xs) for _ in xs]) for _ in range(b))
    return vals[int(.025 * b)], vals[int(.975 * b) - 1]


def boot_diff(a, b_, f, b=B):
    vals = sorted(f([random.choice(a) for _ in a]) - f([random.choice(b_) for _ in b_]) for _ in range(b))
    return vals[int(.025 * b)], vals[int(.975 * b) - 1]


def main():
    bowls, reg = load()
    bowls = mark_playoff(bowls)
    nonpo = [g for g in bowls if not g["playoff"]]
    po = [g for g in bowls if g["playoff"]]
    out = {"n_reg": len(reg), "n_bowls": len(nonpo), "n_playoff": len(po),
           "seasons": f"{min(g['season'] for g in bowls)}-{max(g['season'] for g in bowls)}"}

    # sign check: the prior must point the right way
    out["sign_check_r"] = round(statistics.correlation([g["home_spread"] for g in reg], [g["hp"] - g["ap"] for g in reg]), 3)

    # T1: typical miss (SD of final minus prior)
    m_reg, m_bowl, m_po = [miss(g) for g in reg], [miss(g) for g in nonpo], [miss(g) for g in po]
    out["T1"] = {"sd_reg": sd(m_reg), "sd_bowl": sd(m_bowl), "sd_playoff": sd(m_po),
                 "diff_bowl_minus_reg": sd(m_bowl) - sd(m_reg),
                 "diff_ci": boot_diff(m_bowl, m_reg, sd, 2000)}
    # same thing as 'how often the underdog wins', reg vs bowls (non-pick'em games)
    def dog_rate(gs):
        gs = [g for g in gs if g["home_spread"] != 0 and g["hp"] != g["ap"]]
        return sum((g["hp"] > g["ap"]) != (g["home_spread"] > 0) for g in gs) / len(gs), len(gs)
    out["T1"]["dog_win_reg"], _ = dog_rate(reg)
    out["T1"]["dog_win_bowl"], _ = dog_rate(nonpo)
    # expected underdog wins from the prior, normal on the spread with the bowl SD
    def expect_dogs(gs, s):
        return sum(0.5 * (1 + math.erf(-abs(g["home_spread"]) / s / math.sqrt(2))) for g in gs if g["home_spread"] != 0 and g["hp"] != g["ap"])
    out["T1"]["dog_win_bowl_expected_at_reg_sd"] = expect_dogs(nonpo, sd(m_reg)) / dog_rate(nonpo)[1]

    # by era within bowls
    era = defaultdict(list)
    for g in nonpo: era["2013-2017" if g["season"] <= 2017 else "2018-2025"].append(miss(g))
    out["T1"]["sd_by_era"] = {k: (round(sd(v), 2), len(v)) for k, v in sorted(era.items())}

    # T2: fallen teams
    polls = json.load(open(D / "cfb-preseason-final-polls.json"))
    fallen = []
    for g in nonpo:
        top10 = (polls.get(str(g["season"])) or {}).get("cfbd_preseason", [])[:10]
        for side, sgn in (("home", 1), ("away", -1)):
            if g[side] in top10:
                fallen.append({"season": g["season"], "team": g[side], "miss": sgn * miss(g),
                               "fav": sgn * g["home_spread"] > 0, "prior": sgn * g["home_spread"]})
    fm = [f["miss"] for f in fallen]
    out["T2"] = {"n": len(fallen), "mean_miss": statistics.mean(fm), "ci": boot(fm, statistics.mean),
                 "won": sum(f["miss"] + f["prior"] > 0 for f in fallen),
                 "expected_wins": sum(0.5 * (1 + math.erf(f["prior"] / sd(m_bowl) / math.sqrt(2))) for f in fallen),
                 "short_of_prior": sum(f["miss"] < 0 for f in fallen),
                 "fav_share": sum(f["fav"] for f in fallen) / len(fallen)}

    # T3: favorites' mean miss, bowls vs regular season
    def fav_miss(gs):
        return [(1 if g["home_spread"] > 0 else -1) * miss(g) for g in gs if g["home_spread"] != 0]
    fb, fr = fav_miss(nonpo), fav_miss(reg)
    out["T3"] = {"fav_bowl": statistics.mean(fb), "fav_bowl_ci": boot(fb, statistics.mean),
                 "fav_reg": statistics.mean(fr), "fav_reg_ci": boot(fr, statistics.mean, 1000),
                 "big_fav_bowl": statistics.mean([m for m, g in zip(fav_miss(nonpo), [g for g in nonpo if g["home_spread"] != 0]) if abs(g["home_spread"]) >= 10]),
                 }
    # T4: does the crowd absorb the news before kickoff? Opening vs closing prior,
    # 2023-2025 (CFBD's opening spreads start there). Move = |close - open|;
    # gain = how much smaller the typical miss is from the close than from the open.
    def t4(gs):
        gs = [g for g in gs if g.get("home_spread_open") is not None]
        mv = [abs(g["home_spread"] - g["home_spread_open"]) for g in gs]
        m_open = [(g["hp"] - g["ap"]) - g["home_spread_open"] for g in gs]
        m_close = [miss(g) for g in gs]
        rmse = lambda xs: math.sqrt(sum(x * x for x in xs) / len(xs))
        return {"n": len(gs), "mean_move": statistics.mean(mv), "moved_3plus": sum(m >= 3 for m in mv) / len(mv),
                "rmse_open": rmse(m_open), "rmse_close": rmse(m_close), "gain": rmse(m_open) - rmse(m_close),
                "_mv": mv}
    a, b_ = t4(nonpo), t4(reg)
    # figure numbers with 95% intervals (bootstrap over games)
    def dogs(gs):
        return [int((g["hp"] > g["ap"]) != (g["home_spread"] > 0)) for g in gs if g["home_spread"] != 0 and g["hp"] != g["ap"]]
    dr, db = dogs(reg), dogs(nonpo)
    out["fig"] = {"dog_reg": (statistics.mean(dr), boot(dr, statistics.mean, 1000)),
                  "dog_bowl": (statistics.mean(db), boot(db, statistics.mean)),
                  "dog_bowl_expected": out["T1"]["dog_win_bowl_expected_at_reg_sd"],
                  "move_reg": (b_["mean_move"], boot(b_["_mv"], statistics.mean, 1000)),
                  "move_bowl": (a["mean_move"], boot(a["_mv"], statistics.mean)),
                  "n_dog_reg": len(dr), "n_dog_bowl": len(db)}
    out["T4"] = {"bowl": {k: v for k, v in a.items() if k != "_mv"}, "reg": {k: v for k, v in b_.items() if k != "_mv"},
                 "move_diff_ci": boot_diff(a["_mv"], b_["_mv"], statistics.mean, 2000)}
    if "--json" in sys.argv:
        print(json.dumps(out, default=lambda x: round(x, 3) if isinstance(x, float) else x))
        return
    for k, v in out.items():
        print(k, json.dumps(v, default=str) if isinstance(v, dict) else v)
    print("\nfallen teams:")
    for f in sorted(fallen, key=lambda f: f["miss"]):
        print(f"  {f['season']} {f['team']:18} prior {f['prior']:+5.1f}  miss {f['miss']:+5.1f}")


if __name__ == "__main__":
    main()
