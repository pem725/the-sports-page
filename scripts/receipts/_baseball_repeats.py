"""Shared by the What Repeats baseball receipts (Parts 1 and 3).

The per-player Baseball Savant files stay off git by the editor's rule
(research/constructs/baseball-validation/.gitignore), so the publish run cannot
rebuild the repeat rates from players. Where those files exist (the editor's
machine) this RE-RUNS series/0_repeat_rates.py first; everywhere else it reads
series/repeat_rates.json, the aggregates that script writes and git keeps. Either
way the printed number is compared with what the code produced, which is the
check Issue #26 never had. Player lines come live from the MLB Stats API.
"""
import json
import pathlib
import subprocess
import sys
import urllib.request

BV = pathlib.Path(__file__).resolve().parents[2] / "research" / "constructs" / "baseball-validation"


def repeat_rates():
    if (BV / "data" / "hitters_scored.csv").exists() and (BV / "data" / "pitchers_scored.csv").exists():
        subprocess.run([sys.executable, str(BV / "series" / "0_repeat_rates.py")], check=True,
                       stdout=subprocess.DEVNULL)
    return json.load(open(BV / "series" / "repeat_rates.json"))


def flat(rr, group, prefix):
    out = {}
    for k, v in rr[group].items():
        out[f"{prefix}{k}_r"], out[f"{prefix}{k}_lo"], out[f"{prefix}{k}_hi"] = v["r"], v["lo"], v["hi"]
        out[f"{prefix}n"] = v["n"]
    return out


def season(pid, group, year):
    url = f"https://statsapi.mlb.com/api/v1/people/{pid}/stats?stats=yearByYear&group={group}"
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)
    rows = [s for s in d["stats"][0]["splits"] if s["season"] == str(year) and "team" in s]
    return rows[0]["stat"]
