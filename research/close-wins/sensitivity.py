#!/usr/bin/env python3
"""Re-run analyze.py with first 6-9 games and luck cutoffs of 1, 1.5 and 2 wins.
Writes sensitivity.json: the range of later win rates for the 'lucky' group."""
import json, os, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
runs = []
for f in (6, 7, 8, 9):
    for l in (1.0, 1.5, 2.0):
        env = dict(os.environ, CW_FIRST=str(f), CW_LUCKY=str(l), CW_OUT=".sens_tmp.json")
        subprocess.run([sys.executable, str(HERE / "analyze.py")], env=env, check=True, stdout=subprocess.DEVNULL)
        d = json.load(open(HERE / ".sens_tmp.json"))
        runs.append(dict(first=f, cut=l, n=d["lucky"]["n"], first_per100=d["lucky"]["first_per100"], later_per100=d["lucky"]["later_per100"]))
(HERE / ".sens_tmp.json").unlink()
out = dict(runs=runs, n_versions=len(runs), later_min=min(r["later_per100"] for r in runs),
           later_max=max(r["later_per100"] for r in runs))
(HERE / "sensitivity.json").write_text(json.dumps(out, indent=1) + "\n")
print(out["n_versions"], out["later_min"], out["later_max"])
