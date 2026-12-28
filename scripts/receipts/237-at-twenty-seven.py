#!/usr/bin/env python3
"""Receipt for queue/237-at-twenty-seven.html.

The season files the analysis reads (MLB Stats API, 1901-2026) are a 157 MB cache
kept out of git. Where they exist this RE-RUNS research/at-27/0_age_curve.py;
everywhere else it reads research/at-27/aggregates.json, which that script writes
and git keeps. Griffey's and Ichiro's MVP seasons are checked live against the
MLB Stats API awards and stats feeds. Prints one JSON object; shares are per 100.
"""
import json, pathlib, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
A27 = ROOT / "research" / "at-27"
RAW = ROOT / "research" / "constructs" / "baseball-hitting" / "data" / "raw" / "h2026.json"
if RAW.exists():
    subprocess.run([sys.executable, str(A27 / "0_age_curve.py")], check=True, stdout=subprocess.DEVNULL)
a = json.load(open(A27 / "aggregates.json"))

def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)

def mvp(season):
    aw = get(f"https://statsapi.mlb.com/api/v1/awards/ALMVP/recipients?season={season}")["awards"][0]
    return aw["player"]["id"]

def line(pid, season):
    s = get(f"https://statsapi.mlb.com/api/v1/people/{pid}/stats?stats=yearByYear&group=hitting")
    rows = [x for x in s["stats"][0]["splits"] if x["season"] == str(season) and x.get("sport", {}).get("id", 1) == 1]
    return max(rows, key=lambda x: x["stat"]["plateAppearances"])["stat"]

g, e, i = (a["players"][k] for k in ("115135", "118365", "400085"))
gl = line(115135, 1997)
age = a["league_share_by_age"]
out = {
    "age27_share": 100 * age["27"]["share"],
    "age27_lo": 100 * age["27"]["lo"], "age27_hi": 100 * age["27"]["hi"],
    "age26_share": 100 * age["26"]["share"], "age28_share": 100 * age["28"]["share"],
    "age33_share": 100 * age["33"]["share"],
    "mode_age": a["league_mode_age"],
    "player_seasons_k": a["player_seasons"] / 1000,
    "upto27": 100 * a["league_upto27"], "after27": 100 - 100 * a["league_upto27"],
    "reg_n": a["regulars_at27_n"],
    "reg_ahead": 100 * a["regulars_at27_median_ahead"],
    "reg_ahead_lo": 100 * a["regulars_at27_median_ahead_ci"][0],
    "reg_ahead_hi": 100 * a["regulars_at27_median_ahead_ci"][1],
    "reg_half_ahead": 100 * a["regulars_at27_half_or_more_ahead"],
    "long_ahead": 100 * a["long_median_ahead"],
    "peak_n": a["peak_n"], "peak_median": a["peak_median_age"],
    "peak_27_later": 100 * a["peak_share_27_or_later"],
    "peak_at_27": 100 * a["peak_share_at_27"],
    "peak_before_27": 100 - 100 * a["peak_share_27_or_later"],
    "griffey_ahead": 100 * g["ahead"], "griffey_bases": g["bases"],
    "griffey_hr97": gl["homeRuns"], "griffey_age97": gl["age"],
    "griffey_mvp97": int(mvp(1997) == 115135),
    "edgar_ahead": 100 * e["ahead"], "edgar_year27": e["year27"], "edgar_first_age": e["first_age"],
    "ichiro_ahead": 100 * i["ahead"], "ichiro_first": i["first_year"],
    "ichiro_mvp01": int(mvp(2001) == 400085),
}
print(json.dumps(out))
