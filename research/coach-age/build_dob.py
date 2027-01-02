#!/usr/bin/env python3
"""Birth dates for NFL head coaches in nflverse games 1999-2025, from Wikidata (queried
2027-01-02; query service rate-limited, three queries). Writes research/coach-age/dob.json.
Rule for shared names: keep the entry whose English description says coach; if none does,
the coach is left out. Source limit, stated: Wikidata only (no second independent source),
spot-checked where a news source states an age (Belichick, 74 at the WSJ's Dec. 31, 2026)."""
import json, pathlib
raw = json.load(open(pathlib.Path.home() / ".cache/sports-page/coaches/wikidata_dob.json"))
by = {}
for name, qid, dob, desc in raw["rows"]:
    by.setdefault(name, []).append((qid, dob, desc))
import re
def collapse(c):
    """One entry per Wikidata item: if an item carries two birth dates, keep it when the
    years agree or the description's 'born YYYY' picks one; otherwise drop the item."""
    items = {}
    for qid, dob, desc in c:
        items.setdefault(qid, []).append((dob, desc))
    out = []
    for qid, v in items.items():
        years = {d[:4] for d, _ in v}
        m = re.search(r"born (\d{4})", v[0][1])
        if len(years) == 1: out.append((qid, sorted(v)[0][0], v[0][1]))
        elif m and any(d.startswith(m.group(1)) for d, _ in v): out.append((qid, [d for d, _ in v if d.startswith(m.group(1))][0], v[0][1]))
    return out
out, dropped = {}, []
for name in raw["names"]:
    c = collapse(by.get(name, []))
    coach = [x for x in c if "coach" in x[2].lower()]
    pick = coach if coach else ([x for x in c if "american football" in x[2].lower()] if len(c) == 1 else [])
    if len(pick) == 1:
        out[name] = dict(qid=pick[0][0], dob=pick[0][1], desc=pick[0][2])
    elif len(pick) > 1:
        # several coaches with one name: take the one born 1930-1995 if unique
        p2 = [x for x in pick if 1930 <= int(x[1][:4]) <= 1995]
        p3 = [x for x in p2 if "player" not in x[2].lower()]   # a pure "coach" entry over a "player and coach"
        if len(p2) == 1: out[name] = dict(qid=p2[0][0], dob=p2[0][1], desc=p2[0][2])
        elif len(p3) == 1: out[name] = dict(qid=p3[0][0], dob=p3[0][1], desc=p3[0][2])
        else: dropped.append(name)
    else:
        dropped.append(name)
pathlib.Path(__file__).with_name("dob.json").write_text(json.dumps(dict(source="Wikidata P569, queried 2027-01-02", coaches=out, missing=dropped), indent=1) + "\n")
print(len(out), "with dates;", len(dropped), "missing:", dropped)
