#!/usr/bin/env python3
"""Every FBS postseason game since 2005 -> data/cfb-postseason-games.json.

    python3 scripts/fetch_cfb_postseason.py            # one CFBD call per season (21 calls)
    python3 scripts/fetch_cfb_postseason.py --year 2026

Bowls and playoff games are the natural test of a schedule adjustment: neutral sites,
mostly between conferences, and never used to build the regular-season ratings in
data/cfb-team-games.csv. Feeds the strength-of-schedule study.
"""
import argparse
import json
import os
import pathlib
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT = REPO / "data/cfb-postseason-games.json"


def get(year):
    req = urllib.request.Request(
        f"https://api.collegefootballdata.com/games?year={year}&seasonType=postseason&classification=fbs",
        headers={"Authorization": f"Bearer {os.environ['CFBD_KEY']}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        left = r.headers.get("X-CallLimit-Remaining")
        return json.load(r), left


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int)
    a = ap.parse_args()
    rows = json.loads(OUT.read_text()) if OUT.exists() else []
    years = [a.year] if a.year else range(2005, 2026)
    rows = [r for r in rows if r["season"] not in years]
    for y in years:
        games, left = get(y)
        for g in games:
            if g.get("homePoints") is None or g.get("awayPoints") is None:
                continue
            rows.append(dict(season=y, date=g["startDate"][:10], home=g["homeTeam"], away=g["awayTeam"],
                             hp=g["homePoints"], ap=g["awayPoints"], neutral=bool(g.get("neutralSite")),
                             notes=g.get("notes") or "",
                             fbs=g.get("homeClassification") == "fbs" and g.get("awayClassification") == "fbs"))
    rows.sort(key=lambda r: (r["season"], r["date"], r["home"]))
    OUT.write_text(json.dumps(rows, indent=0) + "\n")
    print(f"{len(rows)} postseason games -> {OUT}; CFBD calls left: {left}")


if __name__ == "__main__":
    main()
