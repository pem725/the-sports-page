"""Regular-season team measures and every playoff game, 1999-2025 (+ 2026 so far).

From the cached nflverse play-by-play (~/.cache/sports-page/nflverse/pbp). Writes
two files beside this script:

  teams.csv   one row per team-season, regular season only:
                games, wins (ties = half), margin (points per game),
                succ_net (offense success rate minus defense's, points of %),
                epa_net (offense EPA/play minus defense's),
                to_net (takeaways minus giveaways per game),
                close_wpct (win share in games decided by 8 or fewer; NA if none),
                late_margin (points per game over the team's last 4 games)
  playoffs.csv one row per playoff game: season, week, home, away, neutral,
                home_won, spread_line (the crowd's line, home favored if > 0)

Run plays only (pass + run, aborted plays out) feed success and EPA, the same
definition as research/controllable-variance. Stdlib only.
"""
import csv, gzip, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PBP = os.path.expanduser("~/.cache/sports-page/nflverse/pbp/play_by_play_{}.csv.gz")
csv.field_size_limit(sys.maxsize)

def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def season_rows(season):
    path = PBP.format(season)
    if not os.path.exists(path): return [], []
    games = {}                                     # gid -> meta
    off = defaultdict(lambda: [0, 0.0, 0.0])       # (season,team) -> plays, succ, epa
    dfn = defaultdict(lambda: [0, 0.0, 0.0])
    give = defaultdict(float)
    with gzip.open(path, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            gid = r["game_id"]
            if gid not in games:
                games[gid] = dict(type=r["season_type"], week=int(r["week"]),
                                  home=r["home_team"], away=r["away_team"],
                                  neutral=r["location"] == "Neutral",
                                  spread=f(r["spread_line"]), hs=0.0, as_=0.0,
                                  date=r["game_date"])
            g = games[gid]
            hs, as_ = f(r["total_home_score"]), f(r["total_away_score"])
            if hs is not None: g["hs"] = max(g["hs"], hs)
            if as_ is not None: g["as_"] = max(g["as_"], as_)
            if g["type"] != "REG": continue
            pos, de = r["posteam"], r["defteam"]
            if not pos: continue
            give[pos] += (f(r["interception"]) or 0) + (f(r["fumble_lost"]) or 0)
            if r["play_type"] in ("pass", "run") and r.get("aborted_play", "0") != "1":
                e = f(r["epa"]); s = f(r["success"])
                if e is None or s is None: continue
                for book, t in ((off, pos), (dfn, de)):
                    book[t][0] += 1; book[t][1] += s; book[t][2] += e
    # per-team regular season game logs
    logs = defaultdict(list)
    po = []
    for gid, g in games.items():
        m = g["hs"] - g["as_"]
        if g["type"] == "REG":
            logs[g["home"]].append((g["date"], m, gid))
            logs[g["away"]].append((g["date"], -m, gid))
        elif m != 0:
            po.append(dict(season=season, week=g["week"], home=g["home"], away=g["away"],
                           neutral=int(g["neutral"]), home_won=int(m > 0),
                           spread_line=g["spread"] if g["spread"] is not None else ""))
    takeaways = defaultdict(float)
    # takeaways = opponents' giveaways in the same games: recompute from logs
    teams = []
    opp_of = {}
    for gid, g in games.items():
        if g["type"] == "REG":
            opp_of[(gid, g["home"])] = g["away"]; opp_of[(gid, g["away"])] = g["home"]
    for t, L in logs.items():
        L.sort()
        n = len(L)
        wins = sum(1 if m > 0 else 0.5 if m == 0 else 0 for _, m, _ in L)
        close = [m for _, m, _ in L if abs(m) <= 8]
        o, d = off[t], dfn[t]
        if not o[0] or not d[0]: continue
        teams.append(dict(
            season=season, team=t, games=n, wins=wins,
            margin=sum(m for _, m, _ in L) / n,
            succ_net=100 * (o[1] / o[0] - d[1] / d[0]),
            epa_net=o[2] / o[0] - d[2] / d[0],
            give=give[t] / n,
            close_wpct=(sum(1 if m > 0 else 0.5 if m == 0 else 0 for m in close) / len(close)) if close else "",
            late_margin=sum(m for _, m, _ in L[-4:]) / min(4, n),
        ))
    # turnover net: opponents' giveaways in this team's games
    tg = {}
    for t, L in logs.items():
        tg[t] = [gid for _, _, gid in L]
    # giveaways per (gid, team) are not kept per game; approximate takeaways from season totals
    return teams, po

def per_game_turnovers(season):
    """Turnover margin per game needs per-game giveaways; a second light pass."""
    path = PBP.format(season)
    gv = defaultdict(float); opp = {}; typ = {}
    with gzip.open(path, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["season_type"] != "REG" or not r["posteam"]: continue
            gid = r["game_id"]
            opp[(gid, r["home_team"])] = r["away_team"]; opp[(gid, r["away_team"])] = r["home_team"]
            gv[(gid, r["posteam"])] += (f(r["interception"]) or 0) + (f(r["fumble_lost"]) or 0)
    net = defaultdict(list)
    for (gid, t), o in opp.items():
        net[t].append(gv.get((gid, o), 0) - gv.get((gid, t), 0))
    return {t: sum(v) / len(v) for t, v in net.items()}

if __name__ == "__main__":
    last = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
    T, P = [], []
    for s in range(1999, last + 1):
        teams, po = season_rows(s)
        if not teams: continue
        ton = per_game_turnovers(s)
        for t in teams:
            t["to_net"] = ton.get(t["team"], 0.0); t.pop("give")
        T += teams; P += po
        print(s, len(teams), "teams", len(po), "playoff games", file=sys.stderr)
    for name, rows in (("teams.csv", T), ("playoffs.csv", P)):
        with open(os.path.join(HERE, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(T), "team-seasons,", len(P), "playoff games")
