#!/usr/bin/env python3
"""The AP preseason poll and the AP final poll, every season 1998-2025, plus 2026's
preseason poll and its latest poll -> data/cfb-preseason-final-polls.json.

    python3 scripts/fetch_preseason_polls.py            # CFBD + Wikipedia check
    python3 scripts/fetch_preseason_polls.py --recheck  # Wikipedia check only, no CFBD calls

Two sources, because one was wrong. CollegeFootballData /rankings (one call a
season, on CFBD_KEY, never printed): the preseason poll is the lowest regular-season
week it stores, the final poll its postseason AP poll. Each season's Wikipedia
rankings page (raw wikitext, no key) is the second source.

Checked 2026-12-08, 29 seasons: every preseason poll agrees team for team. Three
CFBD finals do not:
  2001, 2002  CFBD's "postseason" poll is the last poll BEFORE the bowls (2002 has
              Miami No. 1; Ohio State beat Miami in the title game and finished first).
  2023        CFBD's No. 9 is Mississippi State, a 5-7 team; the AP had Ole Miss.
Where the two sources disagree on WHO is in a final poll, the Wikipedia list is used
and the year is written into "corrections". Disagreements only in the order of two
adjacent teams (ties, 4 seasons) keep CFBD's order and are listed in "order_only".
"""
import json
import os
import pathlib
import re
import sys
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT = REPO / "data/cfb-preseason-final-polls.json"
AP = "AP Top 25"
YEARS = range(1998, 2027)
ALIAS = {"Miami (FL)": "Miami", "Miami (Florida)": "Miami", "Southern California": "USC",
         "Mississippi": "Ole Miss", "Hawaii": "Hawai'i", "Hawaiʻi": "Hawai'i",
         "Texas A&amp;M": "Texas A&M", "Southern Mississippi": "Southern Miss",
         "North Carolina State": "NC State", "Appalachian State": "App State",
         "San Jose State": "San José State"}


def cfbd(year):
    req = urllib.request.Request(f"https://api.collegefootballdata.com/rankings?year={year}",
                                 headers={"Authorization": f"Bearer {os.environ['CFBD_KEY']}",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r), r.headers.get("X-CallLimit-Remaining")


def ap(week):
    for p in week["polls"]:
        if p["poll"] == AP:
            return [r["school"] for r in sorted(p["ranks"], key=lambda r: r["rank"])]
    return None


def norm(s):
    s = re.split(r"\s\|\s*Week", s)[0]
    s = re.sub(r"\[\[[^|\]]*\|([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"''\(.*?\)''|\(''\d+''\)", "", s)
    s = re.sub(r"\(\d+[–-]\d+(?:[–-]\d+)?\)", "", s)
    s = re.sub(r"\{\{.*?\}\}", "", s)
    s = re.sub(r"<ref.*?(</ref>|/>)", "", s)
    s = re.sub(r"<.*?>", "", s)
    s = s.replace("т", "").replace("&nbsp;", " ").replace("*", "").strip()
    return ALIAS.get(s, s)


def wiki(year):
    """(preseason, last filled column, its label) from the AP table on Wikipedia."""
    div = "I-A" if year <= 2005 else "I_FBS"
    url = (f"https://en.wikipedia.org/w/index.php?title={year}_NCAA_Division_{div}"
           "_football_rankings&action=raw")
    req = urllib.request.Request(url, headers={"User-Agent": "sports-page-research"})
    with urllib.request.urlopen(req, timeout=60) as r:
        t = r.read().decode("utf-8")
    i = re.search(r"==\s*AP [Pp]oll\s*==", t).start()
    j, w = t.find("{{ColPollTable", i), t.find('{| class="wikitable', i)
    if w >= 0 and (j < 0 or w < j):                         # 2004-2006: a plain wikitable
        tb = t[w:t.find("\n|}", w)]
        pre, fin = [], []
        for row in re.split(r"\n\|-\n", tb)[1:]:
            cells = [c for c in re.findall(r"^\|(.*)$", row, re.M) if c.strip()]
            if len(cells) < 3:
                continue
            cells = [norm(c.split("|", 1)[1] if any(k in c.split("|", 1)[0] for k in ("bgcolor", "style"))
                          else c) for c in cells]
            pre.append(cells[0])
            fin.append(cells[-1])
        return pre[:25], fin[:25], "Final"
    tb = t[j:t.find("\n}}", j)]
    label = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"^\|[ \t]*Week(\d+)[ \t]*=[ \t]*(.*)$", tb, re.M)}

    def col(n):
        r = {int(m.group(1)): norm(m.group(2))
             for m in re.finditer(rf"^\|[ \t]*Week{n}-(\d+)[ \t]*=[ \t]*(.*)$", tb, re.M)}
        return [r[k] for k in sorted(r) if r[k]]
    filled = [n for n in label if len(col(n)) >= 25]
    return col(min(filled)), col(max(filled)), label[max(filled)]


def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    recheck = "--recheck" in sys.argv
    if not recheck and not os.environ.get("CFBD_KEY"):
        sys.exit("CFBD_KEY is not set (or use --recheck)")
    out, left = {}, None
    for y in YEARS:
        if recheck:
            rec = old[str(y)]
            pre_c, end_c = rec["cfbd_preseason"], rec["cfbd_end"]
        else:
            weeks, left = cfbd(y)
            reg = sorted((w for w in weeks if w["seasonType"] == "regular" and ap(w)), key=lambda w: w["week"])
            post = [w for w in weeks if w["seasonType"] == "postseason" and ap(w)]
            pre_c, end_c = ap(reg[0]), ap(post[0] if post else reg[-1])
            rec = dict(cfbd_preseason=pre_c, cfbd_end=end_c, final=bool(post),
                       end_week=None if post else reg[-1]["week"])
        pre_w, end_w, label = wiki(y)
        time.sleep(0.5)
        rec["wiki_preseason"], rec["wiki_end"], rec["wiki_end_label"] = pre_w, end_w, label
        rec["preseason"] = pre_c if set(pre_c) == set(pre_w) else pre_w
        rec["end"] = end_c if set(end_c) == set(end_w) else end_w
        rec["corrections"] = [k for k, a, b in (("preseason", pre_c, pre_w), ("end", end_c, end_w))
                              if set(a) != set(b)]
        rec["order_only"] = [k for k, a, b in (("preseason", pre_c, pre_w), ("end", end_c, end_w))
                             if set(a) == set(b) and a != b]
        out[str(y)] = rec
    OUT.write_text(json.dumps(out, indent=0, ensure_ascii=False))
    for y, r in out.items():
        if r["corrections"] or r["order_only"]:
            print(y, "corrected:", r["corrections"], "order only:", r["order_only"])
    print(f"{len(out)} seasons -> {OUT}" + ("" if recheck else f"; CFBD calls left: {left}"))


if __name__ == "__main__":
    main()
