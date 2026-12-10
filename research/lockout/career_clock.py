"""The players' clock: how long an MLB career lasts, counted in seasons with at
least one appearance, for everyone who debuted 1975-2005 (careers finished, or
nearly, by 2025). Data: MLB Stats API /sports/1/players?season=Y, 1965-2025,
cached in mlb_player_seasons.json (player id -> seasons). Debuts before 1966 are
excluded because the pull starts in 1965 and could not see an earlier debut.
Run: python3 research/lockout/career_clock.py
"""
import json, os, statistics

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "lockout")
S = json.load(open(os.path.join(HERE, "mlb_player_seasons.json")))
L = sorted(len(v) for v in S.values() if 1975 <= v[0] <= 2005)
n = len(L)
share_le = {k: sum(1 for x in L if x <= k) / n for k in (1, 3, 5, 10, 12)}
cur = [v for v in S.values() if 2025 in v]
early_2025 = sum(1 for v in cur if len([s for s in v if s <= 2025]) <= 3) / len(cur)
out = dict(n=n, median=statistics.median(L), mean=sum(L) / n,
           share_le=share_le, share_first3_2025=early_2025, players_2025=len(cur))
if __name__ == "__main__":
    print(json.dumps(out, indent=1))
