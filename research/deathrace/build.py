#!/usr/bin/env python3
"""Canadian Death Race (solo, 125 km, 24-hour cutoff): every year's starters and finishers,
Dag Aabye's line each year, and how often a runner who finished one year finished the next.

Source: the organizer's own results files (Sinister Sports, sinistersports.ca/deathrace/files/results/),
cached under ~/.cache/sports-page/deathrace (downloaded if missing). Second source: the DUV
ultramarathon database's finisher counts for 2003-2009, which the build must match exactly.

Writes data/deathrace/death-race.json. For Issue 236 (Aabye); receipt: scripts/receipts/236-aabye-death-race.py

Traps found on 2026-12-22:
  - The 2005 page lists a different Aabye (Hans, Dag's son?) -- match on first name, never surname alone.
  - Rows past 24:00 carry a time but no rank: they are over the cutoff, not finishers.
  - 2003-2005 are HTML tables, 2006 a differently laid-out PDF, 2007 on one PDF layout with
    "rank / field" columns; DNF rows keep the "/ field" with no rank.
  - Names change spelling across years ("Aabye, Dag" vs "Aabye,Dag"): compare letters only.
"""
import collections, html, json, pathlib, re, subprocess, urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
CACHE = pathlib.Path.home() / ".cache/sports-page/deathrace"
BASE = "https://sinistersports.ca/deathrace/files/results/"
FILES = {2003: "solo2003.html", 2004: "2004%20Soloists.html", 2005: "2005_Solo.html",
         2006: "SoloistsFinal2006.pdf", **{y: f"solo{y}.pdf" for y in range(2007, 2016)},
         2016: "Solo2016.pdf", 2017: "Solo2017.pdf"}
DUV_FINISHERS = {2003: 62, 2004: 71, 2005: 83, 2006: 80, 2007: 98, 2008: 81, 2009: 80}
BORN = 1941          # May 15, 1941 (race is in early August, so age = year - 1941)


def local(y):
    p = CACHE / FILES[y].replace("%20", "_")
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(BASE + FILES[y], headers={"User-Agent": "Mozilla/5.0"})
        p.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    return p


def key(name):
    return re.sub(r"[^a-z]", "", name.lower())


def html_rows(p):
    s = p.read_text(encoding="latin-1")
    out = []
    for tr in re.findall(r"<tr.*?</tr>", s, re.S | re.I):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).replace("\xa0", " ").strip()
             for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]
        if len(c) > 5 and any(re.match(r"\d+:\d\d", x) for x in c):
            out.append(c)
    return out


def parse_html(y):
    rows = html_rows(local(y))
    people = []
    for c in rows:
        if y == 2003:      # name | city | country | sex | age group | overall | gender | age rank | ...
            name, rank, agr = c[0], c[5], c[7]
        elif y == 2004:    # rank | last | first | ...
            name, rank, agr = c[2] + " " + c[1], c[0], c[6]
        else:              # rank | name | class | class rank | ...
            name, rank, agr = c[1], c[0], c[3]
        people.append(dict(key=key(name), name=name, rank=int(rank) if rank.isdigit() else None,
                                 age_rank=int(agr) if agr.isdigit() else None,
                                 time=next((x for x in reversed(c) if re.match(r"^\d+:\d\d:\d\d$", x)), None)))
    return people


def pdf_text(y):
    return subprocess.run(["pdftotext", "-layout", str(local(y)), "-"], capture_output=True, text=True, check=True).stdout


def parse_2006():
    """2006's PDF wraps some names onto a separate line, so classify each timing line: one that
    carries an age class (M50's) is a finisher, ranked by the number before the class; one with a
    bib and a name but no class is a non-finisher."""
    people = []
    for l in pdf_text(2006).splitlines():
        times = re.findall(r"\d\d:\d\d:\d\d", l)
        if len(times) < 2:
            continue
        m = re.search(r"(\d+)[A-Za-z]*\s+([MF]\d0's)\s+(\d+)\s+\d\d:\d\d:\d\d", l)
        nm = re.match(r"^\s*\d{1,4}\s+([A-Za-z][A-Za-z' .,-]+?)(?=\s{2,}|\s+\d)", l)
        name = nm.group(1).strip() if nm else ""
        if m:
            people.append(dict(key=key(name), name=name, rank=int(m.group(1)), age_rank=int(m.group(3)), time=times[-1]))
        elif nm:
            people.append(dict(key=key(name), name=name, rank=None, age_rank=None, time=None))
    return people


def parse_pdf(y):
    t = pdf_text(y)
    field = collections.Counter(re.findall(r"/ +(\d{2,3})\b", t)).most_common(1)[0][0]
    people = []
    for l in t.splitlines():
        m = re.match(r"^\s{0,4}([A-Za-z][^\d/]*?)\s+(\d+)?\s*/ +" + field + r"\b\s+(\d+)?\s*/ +\d+\s+(\d+)?\s*/ +(\d+)", l)
        if m:
            times = re.findall(r"\d?\d:\d\d:\d\d", l)
            fin = m.group(2) is not None
            people.append(dict(key=key(m.group(1)), name=m.group(1).strip(), rank=int(m.group(2)) if fin else None,
                                           age_rank=int(m.group(4)) if m.group(4) else None,
                                           age_group_n=int(m.group(5)), time=times[-1] if fin else None,
                                           checkpoints=len(times)))
    return people, int(field)


def main():
    years, entrants = {}, {}
    for y in sorted(FILES):
        if y <= 2005:
            p, field = parse_html(y), None
        elif y == 2006:
            p, field = parse_2006(), None
        else:
            p, field = parse_pdf(y)

        fin = sum(v["rank"] is not None for v in p)  # count ranked rows: 2005 has a tie at 50th
        dag = next((v for v in p if "aabye" in v["key"] and "dag" in v["key"]), None)
        years[y] = dict(year=y, starters=field or len(p), finishers=fin, age=y - BORN, aabye=dag)
        entrants[y] = {v["key"]: v for v in p}                # for year-to-year matching
    for y, n in DUV_FINISHERS.items():                       # second source, exact match required
        assert years[y]["finishers"] == n, (y, years[y]["finishers"], n)
    rep = collections.Counter()
    for y in range(2007, 2017):                              # one PDF layout, so names match cleanly
        for k, v in entrants[y].items():
            if k in entrants[y + 1]:
                rep[(v["rank"] is not None, entrants[y + 1][k]["rank"] is not None)] += 1
    out = dict(source=BASE, second_source="DUV statistik.d-u-v.org finisher counts 2003-2009",
               years=[years[y] for y in sorted(years)],
               repeat_2007_2017={"finished_then_finished": rep[(True, True)], "finished_then_not": rep[(True, False)],
                                 "dnf_then_finished": rep[(False, True)], "dnf_then_not": rep[(False, False)]})
    rows = html_rows(local(2003))                            # who was behind him in 2003, by age group
    out["behind_under40_2003"] = sum(1 for c in rows if not (c[5].isdigit() and int(c[5]) <= 21)
                                     and "Aabye" not in c[0] and c[4] in ("16-19", "20-29", "30-39"))
    path = REPO / "data/deathrace/death-race.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for r in out["years"]:
        a = r["aabye"]
        print(r["year"], r["age"], f'{r["finishers"]}/{r["starters"]}', a and (a["rank"], a["time"], a.get("age_rank"), a.get("age_group_n"), a.get("checkpoints")))
    print(out["repeat_2007_2017"])


if __name__ == "__main__":
    main()
