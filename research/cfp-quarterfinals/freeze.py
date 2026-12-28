"""Freeze the inputs for queue/238-cfp-quarterfinals.html (built 2026-12-27).

Reads raw pulls kept in a scratch folder (path as argv[1]):
  cfbd_lines_2026.json            CFBD /lines?year=2026 (one call)
  cfbd_lines_2024.json, _2025     CFBD /lines?year=Y&seasonType=postseason (two calls)
  sum_<espn id>.json              ESPN summary for each 2026 quarterfinal
and writes research/cfp-quarterfinals/inputs.json, which the receipt reads.
Only scores, moneylines and spreads are kept.
"""
import json, os, sys
SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inputs.json")

def ml(lines):
    for prov in ("DraftKings", "ESPN Bet", "Bovada"):
        for l in lines:
            if l.get("provider") == prov and l.get("homeMoneyline") and l.get("awayMoneyline"):
                return prov, l["homeMoneyline"], l["awayMoneyline"], l.get("spread")
    return None

season = []
for g in json.load(open(os.path.join(SRC, "cfbd_lines_2026.json"))):
    if g.get("homeClassification") != "fbs" or g.get("awayClassification") != "fbs": continue
    if g.get("homeScore") is None or g.get("awayScore") is None: continue
    m = ml(g["lines"])
    if not m: continue
    season.append(dict(id=g["id"], type=g["seasonType"], week=g["week"], home=g["homeTeam"], away=g["awayTeam"],
                       hs=g["homeScore"], as_=g["awayScore"], prov=m[0], hml=m[1], aml=m[2], spread=m[3]))

BYE = {401677181, 401677183, 401677182, 401677184, 401769070, 401769072, 401769073, 401769071}
past = []
for y in (2024, 2025):
    for g in json.load(open(os.path.join(SRC, f"cfbd_lines_{y}.json"))):
        if g["id"] in BYE:
            m = ml(g["lines"])
            past.append(dict(id=g["id"], season=y, bye=g["homeTeam"], opp=g["awayTeam"],
                             bye_pts=g["homeScore"], opp_pts=g["awayScore"], prov=m[0], bye_ml=m[1], opp_ml=m[2], bye_spread=m[3]))

qf = []
for eid in ("401874299", "401874320", "401874342", "401874321"):
    d = json.load(open(os.path.join(SRC, f"sum_{eid}.json")))
    c = d["header"]["competitions"][0]; T = {t["homeAway"]: t for t in c["competitors"]}
    p = d["pickcenter"][0]
    qf.append(dict(id=eid, date=c["date"], bowl=d["header"].get("gameNote"),
                   bye=T["home"]["team"]["location"], opp=T["away"]["team"]["location"],
                   bye_rank=T["home"].get("rank"), opp_rank=T["away"].get("rank"),
                   prov=p["provider"]["name"], details=p.get("details"),
                   bye_ml=p["homeTeamOdds"]["moneyLine"], opp_ml=p["awayTeamOdds"]["moneyLine"]))

json.dump(dict(built="2026-12-27", source="CollegeFootballData /lines; ESPN game summaries",
               season_2026=season, bye_games_2024_2025=past, quarterfinals_2026=qf),
          open(OUT, "w"), indent=0)
print(len(season), "rated 2026 games;", len(past), "past bye games;", len(qf), "quarterfinals ->", OUT)
