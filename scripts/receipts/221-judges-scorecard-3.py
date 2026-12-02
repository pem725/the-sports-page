#!/usr/bin/env python3
"""Receipt for queue/221-judges-scorecard-3.html (Judges' Scorecard No. 3).

Reads only committed files:
  research/cfp-committee/rivalry/leverage.json     frozen Thu 11/26 (commit 4cd49e7), before kickoff
  research/cfp-committee/judges/grade-rivalry-2026.json   grade_rivalry.py, after the Dec 1 ranking
  research/cfp-committee/judges/weekly-2026-12-02.json    weekly.py: ranking + season tally
  data/rating-snapshots/, data/brier/cfb-results-2026.json   brier_scorecard.py, season Brier
"""
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
J = REPO / "research/cfp-committee/judges"
sys.path.insert(0, str(REPO / "scripts"))
import brier_scorecard as bs  # noqa: E402

lev = json.loads((REPO / "research/cfp-committee/rivalry/leverage.json").read_text())
grade = json.loads((J / "grade-rivalry-2026.json").read_text())
wk = json.loads((J / "weekly-2026-12-02.json").read_text())
assert not grade["fake"], "graded on simulated games"

calls = {c["team"]: c for c in grade["calls"]}
side = {s["team"]: s for g in lev["games"] for s in g["sides"]}
pct = lambda x: 100 * x  # noqa: E731

out = {
    "games": grade["games"],
    "upsets_expected": grade["expected_upsets"],
    "upsets": grade["upsets"],
    "in_agree": grade["in_agree"],
    "calls": len(grade["calls"]),
    "bye_agree": grade["bye_agree"],
    "committee_right": wk["tally"]["committee"][0],
    "math_right": wk["tally"]["math"][0],
    "h2h_games": wk["tally"]["math"][1],
    "disagreements": len(wk["disagree"]),
    "committee_won_disagreements": sum(d["committee"] == d["winner"] for d in wk["disagree"]),
    "coin_4_of_4": pct(0.5 ** len(wk["disagree"])),
    "usc_win_chance": pct(side["USC"]["p_win"]),
    "usc_before": pct(calls["USC"]["before_in"]),
    "usc_after": pct(calls["USC"]["after_in"]),
    "usc_rank": calls["USC"]["cfp"],
    "bama_before": pct(calls["Alabama"]["before_in"]),
    "bama_after": pct(calls["Alabama"]["after_in"]),
    "bama_rank": calls["Alabama"]["cfp"],
    "ucla_before": pct(calls["UCLA"]["before_in"]),
    "ucla_after": pct(calls["UCLA"]["after_in"]),
    "ucla_rank": calls["UCLA"]["cfp"],
    "indiana_after": pct(calls["Indiana"]["after_in"]),
    "indiana_rank": calls["Indiana"]["cfp"],
    "nd_bye_before": pct(side["Notre Dame"]["bye"]),
    "nd_bye_after": pct(calls["Notre Dame"]["after_bye"]),
}

# season Brier, ours vs the crowd, on frozen snapshots (no network: cache only)
cache = json.loads(bs.CACHE.read_text())
weeks = sorted(int(p.stem.split("-w")[1]) for p in bs.SNAPS.glob(f"{bs.YEAR}-w*.json"))
rows = [r for w in weeks for r in bs.score_week(w, cache, False)]
s = bs.summarize(rows)
out.update(season_games=s["lined"], brier_ours=s["ours_lined"], brier_crowd=s["crowd_lined"],
           crowd_better=int(s["gap"][0] > 0))
print(json.dumps(out))
