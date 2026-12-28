#!/usr/bin/env python3
"""Snapshot every NFL playoff forecaster we can read, once a day, so they can be graded.

Readers lap up playoff percentages from The Athletic, ESPN and the rest; nobody grades
them. This keeps the receipts (editor, 2026-12-28: "let's take a look at them. And let's
stay on top of this stuff").

Sources read here, both free and deterministic:
  espn_fpi   ESPN's Football Power Index API (playoffs, division, Super Bowl)
  crowd      our Odds Board, data/nfl-odds.json: ratings solved from published point
             spreads, so it is the crowd's judgment run through one simulation
Paywalled forecasters (The Athletic's model) come in by hand from CLAIM pastes and are
logged in data/watercooler/predictions.jsonl, never scraped.

Writes data/forecasts/nfl-playoff-odds.jsonl, one row per source per team per day:
  {"date", "season", "week", "source", "team", "playoffs", "division", "title"}
Chances are 0-1. A rerun on the same day replaces that day's rows. Exits 0 with a
warning if a feed fails, so the daily run never stops on it.

  python3 scripts/playoff_forecasts.py            # snapshot today
  python3 scripts/playoff_forecasts.py --report   # today's spread between forecasters
"""
import argparse
import datetime as dt
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "forecasts" / "nfl-playoff-odds.jsonl"
BOARD = ROOT / "data" / "nfl-odds.json"
FPI = "https://site.web.api.espn.com/apis/fitt/v3/sports/football/nfl/powerindex?region=us&lang=en"
UA = {"User-Agent": "Mozilla/5.0 (compatible; sports-page-bot)"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def espn_rows(today):
    d = get(FPI)
    cat = next(c for c in d["categories"] if c["name"] == "projections")
    names = cat["names"]
    season = d["requestedSeason"]["year"]
    week = d["requestedSeason"]["type"].get("week", {}).get("number")
    rows = []
    for t in d["teams"]:
        vals = next(c["values"] for c in t["categories"] if c["name"] == "projections")
        p = dict(zip(names, vals))
        pct = lambda k: None if p.get(k) is None else round(p[k] / 100, 4)
        rows.append({"date": today, "season": season, "week": week, "source": "espn_fpi",
                     "updated": d.get("lastUpdated"), "team": t["team"]["shortDisplayName"],
                     "playoffs": pct("probmakeplayoffs"), "division": pct("probwindiv"),
                     "title": pct("probwintitle")})
    return rows


def crowd_rows(today):
    d = json.loads(BOARD.read_text())
    return [{"date": today, "season": d.get("season"), "week": None, "source": "crowd",
             "updated": d.get("generated"), "team": t["name"], "playoffs": t.get("po"),
             "division": t.get("dv"), "title": None} for t in d["teams"]]


def report(rows):
    by = {}
    for r in rows:
        by.setdefault(r["team"], {})[r["source"]] = r["playoffs"]
    open_ = [(t, s) for t, s in by.items() if any(v is not None and 0.02 < v < 0.98 for v in s.values())]
    gap = lambda s: max(v for v in s.values() if v is not None) - min(v for v in s.values() if v is not None)
    print(f"{'team':12s} {'ESPN FPI':>9s} {'crowd':>7s}  gap")
    for t, s in sorted(open_, key=lambda x: -gap(x[1])):
        f = lambda v: "   -" if v is None else f"{round(100 * v):4d}"
        print(f"{t:12s} {f(s.get('espn_fpi')):>9s} {f(s.get('crowd')):>7s}  {round(100 * gap(s)):3d}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    today = dt.date.today().isoformat()
    rows, failed = [], []
    for name, fn in (("espn_fpi", espn_rows), ("crowd", crowd_rows)):
        try:
            rows += fn(today)
        except Exception as e:  # noqa: BLE001 -- one dead feed must not stop the other
            failed.append(f"{name}: {e}")
    if a.report:
        report(rows)
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    keep = []
    if OUT.exists():
        got = {r["source"] for r in rows}
        keep = [x for x in OUT.read_text().splitlines()
                if x.strip() and not (json.loads(x)["date"] == today and json.loads(x)["source"] in got)]
    OUT.write_text("".join(x + "\n" for x in keep) + "".join(json.dumps(r) + "\n" for r in rows))
    print(f"playoff_forecasts: {len(rows)} rows for {today}" + (f"; FAILED {failed}" if failed else ""))
    if failed:
        print("::warning::playoff_forecasts: " + "; ".join(failed), file=sys.stderr)


if __name__ == "__main__":
    main()
