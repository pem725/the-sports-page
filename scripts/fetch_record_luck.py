#!/usr/bin/env python3
"""Runs, points and records for every MLB and NFL team-season -> data/record-luck.json.

    python3 scripts/fetch_record_luck.py

MLB: the MLB Stats API standings, 1962-2025 (the 162-game era), one call a season,
no key. NFL: data/nfl/nflverse-games.csv (regular season, 1999-2025), no call at all.
Feeds the "your record lies" piece and its receipt. Run once; re-run after a season
ends to add it.
"""
import csv
import json
import pathlib
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT = REPO / "data/record-luck.json"


def mlb():
    rows = []
    for y in range(1962, 2026):
        url = (f"https://statsapi.mlb.com/api/v1/standings?leagueId=103,104&season={y}"
               "&standingsTypes=regularSeason")
        with urllib.request.urlopen(url, timeout=60) as r:
            d = json.load(r)
        for div in d["records"]:
            for t in div["teamRecords"]:
                rows.append(dict(season=y, team=t["team"]["name"], id=t["team"]["id"],
                                 w=t["wins"], l=t["losses"],
                                 rs=t["runsScored"], ra=t["runsAllowed"]))
        time.sleep(0.3)
    return rows


def nfl():
    agg = {}
    with open(REPO / "data/nfl/nflverse-games.csv") as f:
        for g in csv.DictReader(f):
            if g["game_type"] != "REG" or not g["home_score"]:
                continue
            y = int(g["season"])
            if y > 2025:
                continue
            hs, as_ = int(g["home_score"]), int(g["away_score"])
            for team, pf, pa in ((g["home_team"], hs, as_), (g["away_team"], as_, hs)):
                a = agg.setdefault((y, team), dict(season=y, team=team, w=0, l=0, t=0, pf=0, pa=0))
                a["pf"] += pf
                a["pa"] += pa
                a["w" if pf > pa else "l" if pf < pa else "t"] += 1
    return sorted(agg.values(), key=lambda a: (a["season"], a["team"]))


if __name__ == "__main__":
    out = dict(mlb=mlb(), nfl=nfl())
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(f"MLB {len(out['mlb'])} team-seasons, NFL {len(out['nfl'])}: {OUT}")
