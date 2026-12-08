#!/usr/bin/env python3
"""The college playoff's bye teams and their first games -> data/cfp-bye-games.json.

    python3 scripts/fetch_cfp_byes.py            # 1 CFBD call a season
    python3 scripts/fetch_cfp_byes.py --from DIR # reuse saved lines{YEAR}.json

The top four seeds of the 12-team playoff sit out the first round. Seeds come from
the committee's bracket (CFBD carries no seed), so they are typed below; the games,
scores and closing spreads come from CFBD /lines. The spread kept is the median of
the books CFBD lists, turned to the bye team's side (negative = bye team favored).
Add a season after its quarterfinals are played.
"""
import argparse
import json
import os
import pathlib
import statistics
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT = REPO / "data/cfp-bye-games.json"
BYES = {  # committee seeds 1-4
    2024: ["Oregon", "Georgia", "Boise State", "Arizona State"],
    2025: ["Indiana", "Ohio State", "Georgia", "Texas Tech"],
}


def lines(year, cache):
    if cache:
        return json.loads((pathlib.Path(cache) / f"lines{year}.json").read_text())
    req = urllib.request.Request(
        f"https://api.collegefootballdata.com/lines?year={year}&seasonType=postseason",
        headers={"Authorization": f"Bearer {os.environ['CFBD_KEY']}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="cache")
    a = ap.parse_args()
    rows = []
    for year, seeds in BYES.items():
        games = [g for g in lines(year, a.cache) if g["lines"]]
        for seed, team in enumerate(seeds, 1):
            # its first game: the earliest postseason game it played
            g = min((g for g in games if team in (g["homeTeam"], g["awayTeam"])),
                    key=lambda g: g["startDate"])
            home = g["homeTeam"] == team
            sp = statistics.median(l["spread"] for l in g["lines"] if l.get("spread") is not None)
            us, them = (g["homeScore"], g["awayScore"]) if home else (g["awayScore"], g["homeScore"])
            rows.append(dict(season=year, seed=seed, team=team,
                             opponent=g["awayTeam"] if home else g["homeTeam"],
                             date=g["startDate"][:10], points=us, allowed=them,
                             spread=sp if home else -sp))
    OUT.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"{len(rows)} bye-team games -> {OUT}")


if __name__ == "__main__":
    main()
