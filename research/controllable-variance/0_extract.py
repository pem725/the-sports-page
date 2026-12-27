"""Team-game table for the controllable-variance piece (editor, 2026-12-25/27).

One row per team per regular-season game, 2015-2025, from the cached nflverse
play-by-play. Each factor is the team's count minus its opponent's, so every
column is a "net" a coach would recognize.

    margin      points for minus against
    to_net      takeaways minus giveaways (INT + fumbles lost)
    pen_net     opponent's penalty yards minus own
    sack_net    sacks made minus sacks allowed
    expl_net    own 20+ yard plays minus opponent's
    succ_net    own success rate minus opponent's (run + pass plays, %)
    third_net   own third-down conversion rate minus opponent's (%)

Writes data.csv beside this file. Stdlib only, like the daily scripts.
"""
import csv, gzip, os, sys
from collections import defaultdict

PBP = os.path.expanduser("~/.cache/sports-page/nflverse/pbp/play_by_play_{}.csv.gz")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.csv")
csv.field_size_limit(sys.maxsize)

def f(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

rows = []
for season in range(2015, 2026):
    g = defaultdict(lambda: defaultdict(float))   # (game, team) -> tallies
    meta = {}
    with gzip.open(PBP.format(season), "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["season_type"] != "REG": continue
            gid = r["game_id"]
            if gid not in meta:
                meta[gid] = (r["home_team"], r["away_team"], int(r["week"]))
            # final score: take the max seen (scores only rise)
            m = g[(gid, "_score")]
            m["home"] = max(m["home"], f(r["total_home_score"]))
            m["away"] = max(m["away"], f(r["total_away_score"]))
            pos, de = r["posteam"], r["defteam"]
            if r.get("penalty") == "1" and r.get("penalty_team"):
                g[(gid, r["penalty_team"])]["pen_yds"] += f(r["penalty_yards"])
            if not pos: continue
            t = g[(gid, pos)]
            t["giveaways"] += f(r["interception"]) + f(r["fumble_lost"])
            t["sacked"] += f(r["sack"])
            if r["play_type"] in ("pass", "run") and r.get("aborted_play", "0") != "1":
                t["plays"] += 1
                t["succ"] += f(r["success"])
                if f(r["yards_gained"]) >= 20: t["expl"] += 1
            t["third_att"] += f(r["third_down_converted"]) + f(r["third_down_failed"])
            t["third_conv"] += f(r["third_down_converted"])
    for gid, (home, away, week) in meta.items():
        s = g[(gid, "_score")]
        for team, opp, pf, pa in ((home, away, s["home"], s["away"]),
                                  (away, home, s["away"], s["home"])):
            a, b = g[(gid, team)], g[(gid, opp)]
            if not a["plays"] or not b["plays"]: continue
            rate = lambda x, n: 100 * x / n if n else 0.0
            rows.append(dict(
                season=season, week=week, game=gid, team=team,
                margin=pf - pa,
                to_net=b["giveaways"] - a["giveaways"],
                pen_net=b["pen_yds"] - a["pen_yds"],
                sack_net=b["sacked"] - a["sacked"],
                expl_net=a["expl"] - b["expl"],
                succ_net=rate(a["succ"], a["plays"]) - rate(b["succ"], b["plays"]),
                third_net=rate(a["third_conv"], a["third_att"]) - rate(b["third_conv"], b["third_att"]),
            ))
    print(season, len(meta), "games", file=sys.stderr)

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), "team-games ->", OUT)
