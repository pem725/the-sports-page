#!/usr/bin/env python3
"""Receipt for queue/228-bracket-paths.html (2,048 brackets: counting, then weighing).

Reads only committed data: data/cfp-2026-inputs.json, the frozen Dec. 8 snapshot of SP+,
adjusted yards per play and their calibration, written by scripts/cfp_paths.py --freeze.
Prints one JSON object of every printed estimate.
"""
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import cfp_paths as C  # noqa: E402

F = json.loads((REPO / "data/cfp-2026-inputs.json").read_text())
M = C.models(F)
S = {k: C.summarize(p) for k, p in M.items()}
cal = F["calib"]
key = lambda t: t.replace(" ", "")  # noqa: E731
out = {"n_brackets": S["sp"]["n_brackets"], "n_finals": len(S["sp"]["finals"]),
       "best_1in": 1 / S["sp"]["best_bracket"], "best_1in_naive": 1 / S["ypp_naive"]["best_bracket"],
       "half_n": S["sp"]["brackets_for_half"], "half_n_naive": S["ypp_naive"]["brackets_for_half"],
       "ninety_n": S["sp"]["brackets_for_90"]}
for m in ("sp", "ypp", "ypp_naive"):
    fin = sorted(S[m]["finals"].items(), key=lambda kv: -kv[1])
    out[f"{m}_top_final"] = 100 * fin[0][1]
    out[f"{m}_top25"] = 100 * sum(v for _, v in fin[:25])
    out[f"{m}_least_final"] = 100 * fin[-1][1]
    for t in C.SEEDS:
        r = S[m]["reach"][t]
        out[f"{m}_{key(t)}_champ"] = 100 * r[3]
        if m == "sp":
            out[f"sp_{key(t)}_semi"], out[f"sp_{key(t)}_final"] = 100 * r[1], 100 * r[2]
            out[f"heads_{key(t)}"] = -math.log2(r[3])
    out[f"{m}_GaND"] = 100 * S[m]["finals"][("Georgia", "Notre Dame")]
out["top_final_1in"] = 100 / out["sp_top_final"]
# worked example: Notre Dame's quarterfinal, by the law of total probability
p = M["sp"]
pt = p("Tennessee", "Iowa", home=1)
out.update(nd_p_tenn=100 * pt, nd_p_iowa=100 * (1 - pt),
           nd_beats_tenn=100 * p("Notre Dame", "Tennessee"), nd_beats_iowa=100 * p("Notre Dame", "Iowa"),
           nd_qf=100 * (pt * p("Notre Dame", "Tennessee") + (1 - pt) * p("Notre Dame", "Iowa")),
           ga_top=100 * S["sp"]["reach"]["Georgia"][2], nd_bottom=100 * S["sp"]["reach"]["Notre Dame"][2])
# calibration: the past flatters
for k in ("ypp_in", "ypp_out", "sp_out"):
    out[f"{k}_r"], out[f"{k}_right"], out[f"{k}_n"] = cal[k]["r"], cal[k]["right"], cal[k]["n"]
    out[f"{k}_slope"] = cal[k]["slope"]
out["shrink_pct"] = 100 * (1 - cal["ypp_out"]["slope"] / cal["ypp_in"]["slope"])
out["sp_shrink_pct"] = 100 * (1 - cal["sp_out"]["slope"])
for t in ("Georgia", "Notre Dame", "Wake Forest", "Utah", "Miami"):
    out[f"yppnet_{key(t)}"] = F["teams"][t]["ypp_net"]
    out[f"spr_{key(t)}"] = F["teams"][t]["sp"]
# the ladder: what each fact buys (fit on bowls, data/cfp-2026-inputs.json "records")
RC = F["records"]["calib"]
out["bowl_n"] = RC["n_games"]
for m in ("record", "record_sos", "margin", "srs"):
    out[f"lad_{m}_fav"] = 100 * max(S[m]["reach"][t][3] for t in C.SEEDS)
    out[f"lad_{m}_best"] = 1 / S[m]["best_bracket"]
    out[f"lad_{m}_half"] = S[m]["brackets_for_half"]
    out[f"lad_{m}_right"] = RC[m]["right"]
    out[f"lad_{m}_pct"] = 100 * RC[m]["right"] / RC["n_games"]
print(json.dumps(out))
