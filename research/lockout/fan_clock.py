"""The fans' clock: how fast MLB attendance came back after the 1994-95 strike,
measured against the NBA (same economy, no strike).

Both leagues are compared club-for-club: each year-to-year change uses only clubs
present in both seasons, so the 1998 MLB expansion and the 1995/2005 NBA expansions
do not move the line. MLB season Y pairs with the NBA season starting in the fall of
Y. The gap is chained from 1994 and is in log points (about percent).

Data: MLB Stats API attendance (cached to mlb_team_attendance.json on first run);
NBA per-club attendance per game from Basketball-Reference (nba_attendance_1989_2009.json).
Run: python3 research/lockout/fan_clock.py
"""
import json, math, os, time, urllib.request

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "lockout")
CACHE = os.path.join(HERE, "mlb_team_attendance.json")


def mlb_teams():
    if os.path.exists(CACHE):
        return {int(y): d for y, d in json.load(open(CACHE)).items()}
    out = {}
    for y in range(1989, 2010):
        u = f"https://statsapi.mlb.com/api/v1/attendance?leagueId=103,104&season={y}"
        recs = json.load(urllib.request.urlopen(u))["records"]
        out[y] = {str(r["team"]["id"]): [r["attendanceTotalHome"], r["openingsTotalHome"]]
                  for r in recs if r.get("openingsTotalHome")}
        time.sleep(0.2)
    json.dump(out, open(CACHE, "w"))
    return out


def matched_change(a, b, per_game):
    """log change over clubs in both seasons; per_game(d, t) gives (attendance, games)."""
    common = [t for t in a if t in b]
    att_a = sum(per_game(a, t)[0] for t in common) / sum(per_game(a, t)[1] for t in common)
    att_b = sum(per_game(b, t)[0] for t in common) / sum(per_game(b, t)[1] for t in common)
    return math.log(att_b / att_a)


mlb = mlb_teams()
nba = {int(y): d for y, d in json.load(open(os.path.join(HERE, "nba_attendance_1989_2009.json")))["attendance_per_game"].items()}

gap, m_idx, n_idx = {1994: 0.0}, {1994: 0.0}, {1994: 0.0}
for Y in range(1995, 2009):
    m = matched_change(mlb[Y - 1], mlb[Y], lambda d, t: d[t])
    n = matched_change(nba[Y], nba[Y + 1], lambda d, t: (d[t], 1))
    m_idx[Y], n_idx[Y] = m_idx[Y - 1] + m, n_idx[Y - 1] + n
    gap[Y] = 100 * (m_idx[Y] - n_idx[Y])

# fast phase: geometric decay of the gap over the first three seasons after the strike
fast = [gap[Y] for Y in (1995, 1996, 1997, 1998)]
ratio = (fast[-1] / fast[0]) ** (1 / 3)
out = dict(gap={Y: round(g, 1) for Y, g in gap.items()},
           mlb_index={Y: round(100 * v, 1) for Y, v in m_idx.items()},
           nba_index={Y: round(100 * v, 1) for Y, v in n_idx.items()},
           first_gap=gap[1995],
           fast_half_life=math.log(2) / -math.log(ratio),
           share_back_by_1998=1 - gap[1998] / gap[1995],
           residual_1999_2006=sum(gap[Y] for Y in range(1999, 2007)) / 8,
           first_year_closed=min((Y for Y in gap if Y > 1995 and gap[Y] >= 0), default=None))

if __name__ == "__main__":
    for Y in range(1995, 2009):
        print(Y, f"MLB {out['mlb_index'][Y]:+6.1f}  NBA {out['nba_index'][Y]:+6.1f}  gap {out['gap'][Y]:+6.1f}")
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items() if not isinstance(v, dict)})
