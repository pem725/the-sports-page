"""The 2026 field through Week 16, on the measure that held up (points per game).

Reads data/nfl-odds.json (rebuilt every morning by the daily run) and keeps only
games played on or before CUTOFF, so the numbers stop moving once Week 16 is in.
Teams shown: every club the Odds Board gives at least 50 in 100 to make the
playoffs. For each: record, points per game with a 95% range (game-to-game spread
/ sqrt(games)), and points per game over the last four games.

--games CSV uses an nflverse schedules file instead (for drafting before the
daily run has caught up). --html prints the table rows for the issue.
"""
import argparse, csv, json, os, statistics as st
from math import exp, sqrt

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CUTOFF = "2026-12-28"
B_HOME, B_GAP = None, None   # filled from history below

def coefs():
    """Fit P(home wins) = logistic(a*home + b*gap) on 2002-2025, as in 1_analyze."""
    here = os.path.dirname(os.path.abspath(__file__))
    T = {(r["season"], r["team"]): float(r["margin"]) for r in csv.DictReader(open(os.path.join(here, "teams.csv")))}
    G = [g for g in csv.DictReader(open(os.path.join(here, "playoffs.csv"))) if 2002 <= int(g["season"]) <= 2025]
    a = b = 0.0
    for _ in range(40):                       # Newton steps, 2 parameters
        ga = gb = haa = hab = hbb = 0.0
        for g in G:
            x1 = 0 if g["neutral"] == "1" else 1
            x2 = T[(g["season"], g["home"])] - T[(g["season"], g["away"])]
            p = 1 / (1 + exp(-(a * x1 + b * x2))); w = p * (1 - p); e = int(g["home_won"]) - p
            ga += e * x1; gb += e * x2; haa += w * x1 * x1; hab += w * x1 * x2; hbb += w * x2 * x2
        det = haa * hbb - hab * hab
        a += (hbb * ga - hab * gb) / det; b += (haa * gb - hab * ga) / det
    return a, b

def field(games_csv=None):
    odds = json.load(open(os.path.join(REPO, "data", "nfl-odds.json")))
    po = {t["team"]: t["po"] for t in odds["teams"]}
    name = {t["team"]: t["name"] for t in odds["teams"]}
    logs = {t: [] for t in po}
    if games_csv:
        for r in csv.DictReader(open(games_csv)):
            if r["season"] != "2026" or r["game_type"] != "REG" or r["result"] == "" or r["gameday"] > CUTOFF:
                continue
            m = float(r["home_score"]) - float(r["away_score"])
            logs[r["home_team"]].append((r["gameday"], m)); logs[r["away_team"]].append((r["gameday"], -m))
    else:
        for t in odds["teams"]:
            for g in t["sched"]:
                if g["won"] is not None and g["date"] <= CUTOFF:
                    logs[t["team"]].append((g["date"], g["us"] - g["them"]))
    rows = []
    for t, L in logs.items():
        if po[t] < 0.5 or not L: continue
        L.sort(); m = [x for _, x in L]
        w = sum(x > 0 for x in m); l = sum(x < 0 for x in m); ti = sum(x == 0 for x in m)
        ppg = sum(m) / len(m); half = 1.96 * st.stdev(m) / sqrt(len(m))
        rows.append(dict(team=t, name=name[t], record=f"{w}-{l}" + (f"-{ti}" if ti else ""), games=len(m),
                         ppg=ppg, lo=ppg - half, hi=ppg + half, last4=sum(m[-4:]) / 4, po=po[t]))
    rows.sort(key=lambda r: -r["ppg"])
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--games"); ap.add_argument("--html", action="store_true")
    a = ap.parse_args()
    A, B = coefs(); rows = field(a.games)
    if a.html:
        def fmt(v):
            n = round(v)
            return "0" if n == 0 else f"+{n}" if n > 0 else f"&minus;{-n}"
        for r in rows:
            print(f'      <tr><td>{r["name"]}</td><td>{r["record"]}</td><td>{fmt(r["ppg"])}</td>'
                  f'<td>{fmt(r["lo"])} to {fmt(r["hi"])}</td><td>{fmt(r["last4"])}</td></tr>')
    else:
        print(json.dumps({"home_coef": A, "gap_coef": B, "field": rows}, indent=1))
