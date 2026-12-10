"""Nash's fingerprint on third and fourth down: if a mix of run and pass is in
equilibrium, the plays a team mixes between should convert at the same rate.

Data: nflverse play-by-play 2021-2025, regular season, 3rd and 4th downs, no
penalties, kneels, spikes or two-point tries (extracted to
data/nash/nfl-short-yardage-2021-2025.json as [season, game, down, yards to go,
kind, converted]). kind: 'pass' = every dropback (sacks and scrambles included),
'qbrun' = a designed run by a quarterback (20+ attempts that season), 'run' =
any other designed run. Converted = first down or touchdown, no turnover.
Intervals: 95%, bootstrap over games (2,000 draws), for run minus pass.
Run: python3 research/nash/short_yardage.py
"""
import collections, json, os, random

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "nash")
rows = json.load(open(os.path.join(HERE, "nfl-short-yardage-2021-2025.json")))
BUCKETS = [(1, 1), (2, 2), (3, 3), (4, 5), (6, 9), (10, 99)]


def rate(rs, kinds):
    v = [r[5] for r in rs if r[4] in kinds]
    return (sum(v) / len(v) if v else float("nan")), len(v)


out = []
rng = random.Random(29)
for lo, hi in BUCKETS:
    sel = [r for r in rows if lo <= r[3] <= hi]
    by_game = collections.defaultdict(list)
    for r in sel:
        by_game[r[1]].append(r)
    games = list(by_game)
    run, n_run = rate(sel, {"run", "qbrun"})
    rb, n_rb = rate(sel, {"run"})
    qb, n_qb = rate(sel, {"qbrun"})
    ps, n_ps = rate(sel, {"pass"})
    diffs = []
    for _ in range(2000):
        rs = [r for g in rng.choices(games, k=len(games)) for r in by_game[g]]
        diffs.append(rate(rs, {"run", "qbrun"})[0] - rate(rs, {"pass"})[0])
    diffs.sort()
    out.append(dict(yards=f"{lo}" if lo == hi else (f"{lo}-{hi}" if hi < 99 else f"{lo}+"),
                    plays=len(sel), run_share=(n_run) / len(sel), run=run, rb=rb, qb=qb,
                    n_qb=n_qb, pass_=ps, diff=run - ps, lo=diffs[50], hi=diffs[1949]))

if __name__ == "__main__":
    for o in out:
        print(f"{o['yards']:>5} plays {o['plays']:5d} run share {100*o['run_share']:3.0f}  "
              f"run {100*o['run']:3.0f} (RB {100*o['rb']:3.0f}, QB {100*o['qb']:3.0f} n={o['n_qb']})  "
              f"pass {100*o['pass_']:3.0f}  diff {100*o['diff']:+5.1f} [{100*o['lo']:+5.1f}, {100*o['hi']:+5.1f}]")
