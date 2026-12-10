#!/usr/bin/env python3
"""Fetch closing point spreads for every FBS game (postseason, and with --regular the
regular season), 2005-2025, from
CollegeFootballData (/lines, one call per season) and cache them in
data/bowls/bowl-lines-2005-2025.json. Prints calls remaining; never prints the key.
Spread convention stored: home_spread = points the HOME team is expected to win by
(CFBD's 'spread' is from the home side, negative = home favored, so we flip it).
Provider preference: consensus, else the median across providers. The opening
spread (same convention) is kept where CFBD has one."""
import json, os, statistics, sys, urllib.request, pathlib
KIND = "regular" if "--regular" in sys.argv else "postseason"
OUT = pathlib.Path(__file__).resolve().parents[2] / ("data/bowls/regular-lines-2013-2025.json" if KIND == "regular" else "data/bowls/bowl-lines-2005-2025.json")
FIRST = 2013 if KIND == "regular" else 2005  # CFBD carries no lines before 2013
key = os.environ["CFBD_KEY"]
rows = []
for yr in range(FIRST, 2026):
    req = urllib.request.Request(
        f"https://api.collegefootballdata.com/lines?year={yr}&seasonType={KIND}",
        headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        left = r.headers.get("X-CallLimit-Remaining")
        data = json.load(r)
    n = 0
    for g in data:
        ls = [l for l in g.get("lines") or [] if l.get("spread") is not None]
        if not ls:
            continue
        cons = [l for l in ls if (l.get("provider") or "").lower() == "consensus"]
        sp = float(cons[0]["spread"]) if cons else statistics.median(float(l["spread"]) for l in ls)
        op = [float(l["spreadOpen"]) for l in (cons or ls) if l.get("spreadOpen") is not None]
        sp_open = -statistics.median(op) if op else None
        rows.append({"season": yr, "id": g["id"], "date": (g.get("startDate") or "")[:10],
                     "home": g["homeTeam"], "away": g["awayTeam"],
                     "hp": g.get("homeScore"), "ap": g.get("awayScore"),
                     "home_spread": -sp, "home_spread_open": sp_open, "provider": "consensus" if cons else "median",
                     "n_providers": len(ls)})
        n += 1
    print(yr, len(data), "games", n, "with a line; calls left", left)
OUT.write_text(json.dumps(rows, indent=0) + "\n")
print("wrote", len(rows), "->", OUT)
