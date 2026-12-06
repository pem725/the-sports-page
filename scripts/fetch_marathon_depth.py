#!/usr/bin/env python3
"""How deep is the marathon? Yearly counts of fast performances, 2001 onward.

    python3 scripts/fetch_marathon_depth.py            # fetch (cached) and write data/marathon-depth.json
    python3 scripts/fetch_marathon_depth.py --report   # print the table from the json

Source: World Athletics top lists (road running, marathon, all performances), the
public pages at worldathletics.org/records/toplists/... Their robots file allows them;
the editor confirmed the terms permit educational use (2026-12-06). One request about
every 0.8 s, and every page is cached under data/private/wa-cache/ (gitignored path
not needed: the cache is raw HTML and is NOT committed), so a rerun costs nothing.

Counted for each year and sex:
  - performances and distinct athletes under each cutoff
      men:   2:05, 2:10, 2:15       women: 2:20, 2:25, 2:30
  - the same for athletes listed as USA
  - LIST DEPTH: the slowest mark on the year's list. A cutoff is reported only when the
    list runs past it; otherwise the count is None, never a silent undercount. (Men 2001
    stops at 2:17:00; men 2025 runs to 2:37:00.)

Limits, stated: the lists start in 2001; a fuller list in later years is partly better
record-keeping, not only faster running; the current year is incomplete.
"""
import json
import pathlib
import re
import sys
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
CACHE = REPO / "data/private/wa-cache"
OUT = REPO / "data/marathon-depth.json"
YEARS = range(2001, 2027)
CUTS = {"men": ["2:05:00", "2:10:00", "2:15:00"], "women": ["2:20:00", "2:25:00", "2:30:00"]}
ROW = re.compile(r'data-th="Mark">\s*([\d:]+)\s*</td>.*?data-th="Competitor">\s*<a href="/athletes/[^"]*?(\d+)"'
                 r'.*?data-th="Nat">(.*?)</td>', re.S)


def secs(m):
    h, mi, s = (int(x) for x in m.split(":"))
    return h * 3600 + mi * 60 + s


def page(sex, year, p):
    f = CACHE / f"{sex}-{year}-{p:03d}.html"
    if f.exists():
        return f.read_text()
    url = (f"https://worldathletics.org/records/toplists/road-running/marathon/all/{sex}/senior/{year}"
           f"?regionType=world&page={p}&bestResultsOnly=false")
    req = urllib.request.Request(url, headers={"User-Agent": "the-sports-page-research (educational)"})
    for attempt in range(3):
        try:
            t = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)
    time.sleep(0.8)
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(t)
    return t


def rows(t):
    out = []
    for mark, aid, nat in ROW.findall(t):
        n = re.search(r"\b([A-Z]{3})\b", re.sub(r"<[^>]+>", " ", nat))
        out.append((secs(mark), aid, n.group(1) if n else None))
    return out


def year(sex, y):
    limit = max(secs(c) for c in CUTS[sex])
    perf, p, deep = [], 1, None
    while True:
        r = rows(page(sex, y, p))
        if not r:
            break
        perf += r
        deep = r[-1][0]
        if deep > limit:
            break                         # past the slowest cutoff; no need to read further
        p += 1
    res = dict(year=y, sex=sex, pages=p, slowest_read=deep, list_reaches=deep > limit if deep else False)
    for c in CUTS[sex]:
        s = secs(c)
        ok = deep is not None and deep >= s
        sub = [x for x in perf if x[0] < s]
        usa = [x for x in sub if x[2] == "USA"]
        res[c] = dict(perfs=len(sub) if ok else None, athletes=len({x[1] for x in sub}) if ok else None,
                      usa_perfs=len(usa) if ok else None, usa_athletes=len({x[1] for x in usa}) if ok else None)
    return res


def report(d):
    for sex in ("men", "women"):
        cs = CUTS[sex]
        print(f"\n{sex}: performances (athletes) under each mark; USA athletes")
        print("year  " + "".join(f"{c[:4]:>16}" for c in cs) + "   USA@" + cs[-1][:4])
        for r in d[sex]:
            cells = "".join(f"{(str(r[c]['perfs']) + ' (' + str(r[c]['athletes']) + ')') if r[c]['perfs'] is not None else 'list too short':>16}" for c in cs)
            print(f"{r['year']}  {cells}   {r[cs[-1]]['usa_athletes']}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        report(json.loads(OUT.read_text()))
        sys.exit()
    d = {"source": "World Athletics top lists, marathon, all performances", "fetched": time.strftime("%Y-%m-%d"),
         "cuts": CUTS, "men": [], "women": []}
    for sex in ("men", "women"):
        for y in YEARS:
            r = year(sex, y)
            d[sex].append(r)
            c = CUTS[sex][-1]
            print(f"{sex} {y}: {r['pages']} pages, list reaches {r['slowest_read']}s, under {c}: {r[c]['perfs']} perfs, "
                  f"{r[c]['athletes']} athletes, USA {r[c]['usa_athletes']}", flush=True)
            OUT.write_text(json.dumps(d, indent=1))
    report(d)
