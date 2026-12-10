"""Difference in differences: MLB attendance per game around the 1994-95 strike,
with the NBA as the control league (same economy, no strike).

Pairing: MLB season Y is compared with the NBA season that starts in the fall of Y
(file key Y+1), so both changes cover the same stretch of the economy. NBA changes
use only clubs present in both seasons (expansion in 1995-96 would otherwise add
Toronto and Vancouver to one side). Changes are log points.

Placebo years (every other pair) show how big a DiD is when nothing happened.
Limits: NBA arenas ran near capacity, so the control can barely rise; MLB 1993 and
1998 include expansion clubs. Run: python3 research/lockout/did_attendance.py
"""
import json, math, os, statistics

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "lockout")
mlb = json.load(open(os.path.join(HERE, "mlb_attendance.json")))
mlb_pg = {int(y): v[2] / v[1] for y, v in mlb.items() if v[1]}
nba = {int(y): d for y, d in json.load(open(os.path.join(HERE, "nba_attendance_1989_2009.json")))["attendance_per_game"].items()}

rows = []
for y in range(1989, 2000):
    a, b = nba[y + 1], nba[y + 2]
    common = [t for t in a if t in b]
    n = math.log(sum(b[t] for t in common) / sum(a[t] for t in common))
    m = math.log(mlb_pg[y + 1] / mlb_pg[y])
    rows.append(dict(pair=f"{y}->{y+1}", mlb=100 * m, nba=100 * n, did=100 * (m - n)))

strike = next(r for r in rows if r["pair"] == "1994->1995")
# placebos: drop the strike pair and the two MLB expansion pairs (1992->93, 1997->98)
placebo = [r["did"] for r in rows if r["pair"] not in ("1994->1995", "1992->1993", "1997->1998")]
sd = statistics.stdev(placebo)
out = dict(rows=rows, strike_did=strike["did"], placebo_sd=sd, placebo_n=len(placebo),
           strike_in_sds=strike["did"] / sd)
if __name__ == "__main__":
    for r in rows:
        print(f'{r["pair"]}  MLB {r["mlb"]:+6.1f}  NBA {r["nba"]:+6.1f}  DiD {r["did"]:+6.1f}')
    print(f'strike DiD {strike["did"]:+.1f} log pts; placebo sd {sd:.1f} (n={len(placebo)}); '
          f'{strike["did"]/sd:.1f} sds')
