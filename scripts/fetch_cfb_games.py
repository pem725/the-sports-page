#!/usr/bin/env python3
"""FBS games with opponents, sites and scores, 2005 on.

    python3 scripts/fetch_cfb_games.py --type postseason     # -> data/cfb-postseason-games.json
    python3 scripts/fetch_cfb_games.py --type regular        # -> data/cfb-regular-games.json
    python3 scripts/fetch_cfb_games.py --type regular --year 2026

One CFBD call per season. The regular season builds the record, schedule and margin
ratings (scripts/cfb_record_ratings.py); the postseason tests them, because bowls are
neutral, mostly between conferences, and never used to build the ratings.
data/cfb-team-games.csv has scores but no opponent or site, which is why this exists.
"""
import argparse
import json
import os
import pathlib
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT = {"postseason": REPO / "data/cfb-postseason-games.json", "regular": REPO / "data/cfb-regular-games.json"}


def get(year, kind):
    req = urllib.request.Request(
        f"https://api.collegefootballdata.com/games?year={year}&seasonType={kind}&classification=fbs",
        headers={"Authorization": f"Bearer {os.environ['CFBD_KEY']}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r), r.headers.get("X-CallLimit-Remaining")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=OUT, default="postseason")
    ap.add_argument("--year", type=int)
    a = ap.parse_args()
    out = OUT[a.type]
    rows = json.loads(out.read_text()) if out.exists() else []
    last = 2026 if a.type == "regular" else 2025
    years = [a.year] if a.year else list(range(2005, last + 1))
    rows = [r for r in rows if r["season"] not in years]
    left = None
    for y in years:
        games, left = get(y, a.type)
        for g in games:
            if g.get("homePoints") is None or g.get("awayPoints") is None:
                continue
            rows.append(dict(season=y, week=g.get("week"), date=g["startDate"][:10], home=g["homeTeam"],
                             away=g["awayTeam"], hp=g["homePoints"], ap=g["awayPoints"],
                             neutral=bool(g.get("neutralSite")), notes=g.get("notes") or "",
                             hc=g.get("homeClassification"), ac=g.get("awayClassification"),
                             fbs=g.get("homeClassification") == "fbs" and g.get("awayClassification") == "fbs"))
    rows.sort(key=lambda r: (r["season"], r["date"], r["home"]))
    out.write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n]\n")
    print(f"{len(rows)} {a.type} games -> {out}; CFBD calls left: {left}")


if __name__ == "__main__":
    main()
