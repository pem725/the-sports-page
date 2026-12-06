#!/usr/bin/env python3
"""Data for the "What counts as an upset?" slider (Deeper Dive on Issue 223).

    python3 scripts/build_upset_cutoff.py      # writes data/upset-cutoff.json

Issue 223 calls a win an upset when our Elo gave it under 30 in 100. That line is a
choice. This re-runs the piece's two models at every cutoff from 10 to 50 in 100, so
the reader can drag the line and see whether the finding survives:

  (a) let go, per 100 coaches, after a 6-6 season with 0..3 upsets
      (record and preseason rating held fixed; coaches who left for another job set aside)
  (b) next year's wins per 12 for each extra upset, holding the end-of-season rating

Same panel, same Elo and same models as scripts/receipts/223-upsets-keep-coach.py;
only the cutoff moves. Intervals: 95%, coach-seasons resampled (400 draws).
Reads only committed data. Editor's idea, 2026-12-06, after the Athletic's marathon
"drag the cutoff" chart: show the reader that a definition is a choice.
"""
import collections
import csv
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "research/coach-keep-or-fire"))
import upsets as U  # noqa: E402

CUTS = list(range(10, 51, 5))
DRAWS = 400

games, _ = U.elo_games()
C = list(csv.DictReader(open(REPO / "data/cfb-coaches.csv")))
by_sy = collections.defaultdict(list); where = collections.defaultdict(set)
for c in C:
    by_sy[(int(c["year"]), c["school"])].append(c["coach"]); where[(int(c["year"]), c["coach"])].add(c["school"])


def panel_at(cut):
    U.UPSET_P = cut / 100                      # team_seasons reads the module global
    ts = U.team_seasons(games)
    rows = []
    for (yr, school), coaches in by_sy.items():
        if not 2006 <= yr <= 2024 or (yr, school) not in ts or len(coaches) > 1:
            continue
        t, nxt = ts[(yr, school)], ts.get((yr + 1, school))
        if t["g"] < 10 or not nxt or nxt["g"] < 8:
            continue
        coach = coaches[0]
        kept = coach in by_sy.get((yr + 1, school), [])
        moved = (not kept) and bool(where.get((yr + 1, coach), set()) - {school})
        rows.append((kept, moved, t["w"] / t["g"], t["start"], t["end"], t["upsets"], t["bad_losses"],
                     12 * nxt["w"] / nxt["g"]))
    return np.array(rows, float)


def pct(a):
    return [round(float(v), 1) for v in np.percentile(a, [2.5, 97.5])]


out = {"cuts": [], "method": __doc__.split("\n\n")[2].strip(), "draws": DRAWS}
for cut in CUTS:
    A = panel_at(cut)
    kept, moved, wpct, start, end, ups, bad, nxt = A.T
    stay = moved == 0
    mid = wpct == 0.5
    Xa = np.column_stack([wpct, (start - 1500) / 100, ups, bad])[stay]
    ya = 1 - kept[stay]
    x0 = np.array([1, 0.5, (np.median(start[mid]) - 1500) / 100, 0, 0.0])

    def letgo(b, u):
        x = x0.copy(); x[3] = u
        return 100 / (1 + math.exp(-x @ b))
    ba = U.logit(Xa, ya)
    rng = np.random.default_rng(7)
    bb = [U.logit(Xa[i], ya[i]) for i in (rng.integers(0, len(ya), len(ya)) for _ in range(DRAWS))]

    Xb = np.column_stack([np.ones(len(A)), (end - 1500) / 100, wpct, ups, bad])
    fit = lambda i: np.linalg.lstsq(Xb[i], nxt[i], rcond=None)[0]  # noqa: E731
    cb = fit(np.arange(len(A)))
    rng = np.random.default_rng(11)
    bs = np.array([fit(rng.integers(0, len(A), len(A))) for _ in range(DRAWS)])

    out["cuts"].append(dict(
        cut=cut,
        upsets_per_season=round(float(ups.mean()), 2),
        seasons_with_upset=round(100 * float((ups >= 1).mean()), 1),
        letgo=[round(letgo(ba, u), 1) for u in range(4)],
        letgo_ci=[pct([letgo(b, u) for b in bb]) for u in range(4)],
        next_per_upset=round(float(cb[3]), 2),
        next_per_upset_ci=[round(float(v), 2) for v in np.percentile(bs[:, 3], [2.5, 97.5])],
        seasons=int(stay.sum()),
    ))
    print(f"cut {cut}: let go 0/1/3 upsets {out['cuts'][-1]['letgo'][0]}/{out['cuts'][-1]['letgo'][1]}/"
          f"{out['cuts'][-1]['letgo'][3]}  next wins per upset {cb[3]:+.2f}  "
          f"seasons with an upset {out['cuts'][-1]['seasons_with_upset']}%")

(REPO / "data/upset-cutoff.json").write_text(json.dumps(out, indent=1))
print("wrote data/upset-cutoff.json")

# Inline the numbers into the page, so the slider works offline and can never drift
# from this script (same pattern as every-program.html).
import re  # noqa: E402
page = REPO / "published/223-upsets-keep-coach-deeper.html"
if page.exists():
    html = page.read_text()
    new, n = re.subn(r"/\*UPSET_DATA\*/.*?/\*END_UPSET_DATA\*/",
                     lambda m: "/*UPSET_DATA*/" + json.dumps(out, separators=(",", ":")) + "/*END_UPSET_DATA*/",
                     html, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"{page.name}: data markers not found")
    page.write_text(new)
    print(f"injected into {page.relative_to(REPO)}")
