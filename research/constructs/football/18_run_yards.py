#!/usr/bin/env python3
"""Every NFL regular-season run, reduced to a count of runs by yards gained.

    python3 research/constructs/football/18_run_yards.py   # needs data/raw/dl/pbp_*.csv.gz

The play-by-play is 100+ MB a season and is not committed. What a receipt needs
from it is only the distribution of yards on one carry, so this writes that,
small enough to commit: data/run_yards.csv (season, yards, runs). The receipt for
Issue "90 of 92 backs" (scripts/receipts/215-henderson.py) reads it, so the
run-to-run spread it quotes can be recomputed by anybody, in CI, without the raw.

A run: a regular-season designed rush (rush_attempt == 1), kneel-downs, QB
scrambles, two-point tries and aborted snaps left out.
"""
import collections
import csv
import gzip
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw", "dl")
OUT = os.path.join(HERE, "data", "run_yards.csv")


def main():
    counts = collections.Counter()
    for name in sorted(os.listdir(RAW)):
        if not (name.startswith("pbp_") and name.endswith(".csv.gz")):
            continue
        with gzip.open(os.path.join(RAW, name), "rt") as f:
            for row in csv.DictReader(f):
                if (row["season_type"] != "REG" or row["rush_attempt"] != "1"
                        or row["qb_kneel"] == "1" or row["qb_scramble"] == "1"
                        or row["two_point_attempt"] == "1" or row.get("aborted_play") == "1"
                        or row["yards_gained"] in ("", "NA")):
                    continue
                counts[(int(row["season"]), int(float(row["yards_gained"])))] += 1
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["season", "yards", "runs"])
        for (s, y), n in sorted(counts.items()):
            w.writerow([s, y, n])
    print(f"wrote {OUT}: {sum(counts.values())} runs, {len(counts)} rows")


if __name__ == "__main__":
    main()
