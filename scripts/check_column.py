#!/usr/bin/env python3
"""Fact-check a pasted sports column: every number we can reach, against the feeds.

Built 2026-12-30 on the editor's ask ("I need to be able to flag these things right
away ... check every number"), after a hand check of an Athletic Notre Dame-Iowa
piece and its comment thread found the box-score facts mostly right and the framing
wrong: "10 of 11 opponents qualified for bowls" (10 eligible, 8 playing), a
close-game reputation (25 of 49), a fumble placed at the wrong 20.

Two passes, both feed-settled:
  1. SCORES AND RECORDS -- every score-shaped number, through check_scores.verify
     over the whole season so far (ESPN, then a second feed where one exists).
  2. TEAM SEASON STATS -- counts, per-game rates and national ranks ("34 sacks",
     "12.7 points a game", "No. 3 in fewest turnovers lost", "led the nation in
     sacks", "top 10 in fewest penalties"). College: CFBD box scores summed over the
     season (feed 1), ESPN team statistics for the named team (feed 2). NFL: ESPN
     team statistics for all 32 (one feed, marked so).

Verdicts: OK (matches), OFF (a named team and stat, and the number is not what the
feed says), CHECK (the team had to be inferred, or the feeds disagree), UNCHECKED
(no stat we can compute). Ranks pass within one place either way (ties, and
total vs per game). Precision over recall, as with check_scores: a checker that
cries wolf gets switched off.

The column itself never enters the repo: pass a file outside it (the scratchpad)
or pipe it in. --json prints the checks in the shape the claims ledger keeps
(a short quote, the verdict, the source), for pasting into the entry's "checks".

Usage
  python3 scripts/check_column.py /path/to/paste.txt --league cfb
  pbpaste | python3 scripts/check_column.py - --league nfl --season 2026
  python3 scripts/check_column.py paste.txt --league cfb --no-scores   # stats only, fast
CFBD cost: one call per box-score week not yet cached, plus one for the postseason
(refreshed once a day). Check X-CallLimit-Remaining before a big run.
"""
import argparse, datetime as dt, glob, json, os, pathlib, re, sys, tempfile, time, urllib.request
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CACHE = pathlib.Path.home() / ".cache/sports-page"
GT = CACHE / "cfbd/gt"
UA = {"User-Agent": "TheSportsPage-columncheck/1.0"}
ORD = r"(?:st|nd|rd|th)?"

# stat key -> (phrases, kind). kind 'count' = season total or per game; 'pct' = a rate in percent.
# "low" stats are good when small (rank 1 = fewest).
STATS = {
    "sacks":        ([r"sacks?"], "count", False),
    "sacks_allowed":([r"sacks? allowed", r"sacks? given up", r"(?:been )?sacked"], "count", True),
    "giveaways":    ([r"turnovers? lost", r"turnovers? committed", r"giveaways?", r"turnovers?"], "count", True),
    "takeaways":    ([r"takeaways?", r"turnovers? forced"], "count", False),
    "penalties":    ([r"penalties(?: committed)?"], "count", True),
    "penalty_yds":  ([r"penalty yards"], "count", True),
    "tfl":          ([r"tackles? for loss", r"TFLs?"], "count", False),
    "tfl_allowed":  ([r"TFLs? allowed", r"tackles? for loss allowed"], "count", True),
    "third":        ([r"third[- ]down(?: conversions?| conversion rate)?", r"third downs"], "pct", False),
    "fourth":       ([r"fourth[- ]down(?: conversions?| conversion rate)?", r"fourth downs"], "pct", False),
    "ypp":          ([r"yards per play", r"yards a play"], "rate", False),
    "points":       ([r"points (?:a|per) game", r"points"], "count", False),
    "points_allowed":([r"points allowed", r"points (?:a|per) game allowed"], "count", True),
    "rush_yds":     ([r"rushing yards", r"rush(?:ing)? yards"], "count", False),
    "pass_yds":     ([r"passing yards"], "count", False),
    "total_yds":    ([r"total yards", r"yards of offense"], "count", False),
}
ALLOWED = re.compile(r"\b(allow(?:s|ed|ing)?|gives? up|gave up|surrender(?:s|ed)?|yield(?:s|ed)?|against)\b", re.I)
DEFENSE = re.compile(r"\b(defense|defensive)\b", re.I)


def fetch(url, cache, max_age_h=20, headers=None):
    p = CACHE / "columncheck" / cache
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and time.time() - p.stat().st_mtime < max_age_h * 3600:
        return json.loads(p.read_text())
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    p.write_text(json.dumps(d))
    return d


# ---------------------------------------------------------------- college: CFBD box scores (feed 1)
def cfbd_get(path, out):
    key = os.environ.get("CFBD_KEY")
    if not key:
        raise RuntimeError("CFBD_KEY not set (source ~/.config/secrets/tokens.env)")
    req = urllib.request.Request("https://api.collegefootballdata.com" + path,
                                 headers={**UA, "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        left = r.headers.get("X-CallLimit-Remaining")
        out.write_bytes(r.read())
    if left:
        print(f"  (CFBD calls left: {left})", file=sys.stderr)


def cfb_table(season, asof):
    GT.mkdir(parents=True, exist_ok=True)
    weeks = range(1, 17)
    start = dt.date(season, 8, 22)
    for w in weeks:
        f = GT / f"games_teams_{season}_w{w}.json"
        if (start + dt.timedelta(weeks=w)) > asof + dt.timedelta(days=7):
            break
        if not f.exists():   # an empty week, once fetched, stays fetched: never pay twice
            try:
                cfbd_get(f"/games/teams?year={season}&week={w}&seasonType=regular", f)
            except Exception as ex:
                print(f"  week {w}: {ex}", file=sys.stderr)
    post = GT / f"games_teams_{season}_post.json"
    if asof >= dt.date(season, 12, 13) and (not post.exists() or time.time() - post.stat().st_mtime > 20 * 3600):
        try:
            cfbd_get(f"/games/teams?year={season}&week=1&seasonType=postseason", post)
        except Exception as ex:
            print(f"  postseason: {ex}", file=sys.stderr)
    T = defaultdict(lambda: defaultdict(float))
    for f in glob.glob(str(GT / f"games_teams_{season}_*.json")):
        try:
            G = json.load(open(f))
        except Exception:
            continue
        for g in G if isinstance(G, list) else []:
            if len(g.get("teams", [])) != 2:
                continue
            a, b = g["teams"]
            for me, op in ((a, b), (b, a)):
                s = {x["category"]: x["stat"] for x in me["stats"]}
                o = {x["category"]: x["stat"] for x in op["stats"]}
                n = lambda d, k: float(str(d.get(k, 0) or 0).replace(",", "") or 0)
                pr = lambda d, k: [float(v or 0) for v in (str(d.get(k, "0-0")).split("-") + ["0"])[:2]]
                d = T[me["team"]]
                d["g"] += 1
                d["points"] += float(me["points"] or 0); d["points_allowed"] += float(op["points"] or 0)
                d["sacks"] += n(s, "sacks"); d["sacks_allowed"] += n(o, "sacks")
                d["giveaways"] += n(s, "turnovers"); d["takeaways"] += n(o, "turnovers")
                p, y = pr(s, "totalPenaltiesYards"); d["penalties"] += p; d["penalty_yds"] += y
                d["tfl"] += n(s, "tacklesForLoss"); d["tfl_allowed"] += n(o, "tacklesForLoss")
                c, at = pr(s, "thirdDownEff"); d["third_c"] += c; d["third_a"] += at
                c, at = pr(o, "thirdDownEff"); d["third_allowed_c"] += c; d["third_allowed_a"] += at
                c, at = pr(s, "fourthDownEff"); d["fourth_c"] += c; d["fourth_a"] += at
                d["rush_yds"] += n(s, "rushingYards"); d["pass_yds"] += n(s, "netPassingYards"); d["total_yds"] += n(s, "totalYards")
                d["rush_yds_allowed"] += n(o, "rushingYards"); d["pass_yds_allowed"] += n(o, "netPassingYards")
                d["total_yds_allowed"] += n(o, "totalYards")
                d["plays"] += n(s, "rushingAttempts") + pr(s, "completionAttempts")[1]
                d["plays_allowed"] += n(o, "rushingAttempts") + pr(o, "completionAttempts")[1]
    top = max((d["g"] for d in T.values()), default=0)
    return {t: d for t, d in T.items() if d["g"] >= max(8, top - 5)}   # FBS teams with a full season


def espn_team_stats(lg, team_id, season):
    path = "college-football" if lg == "cfb" else "nfl"
    d = fetch(f"https://site.api.espn.com/apis/site/v2/sports/football/{path}/teams/{team_id}/statistics?season={season}",
              f"espn-{lg}-{team_id}-{season}.json")
    flat = {}
    for side, key in (("stats", ""), ("opponent", "opp_")):
        block = d.get("results", {}).get(side)
        if isinstance(block, list):
            block = block[0] if block else {}
        for c in (block or {}).get("categories", []):
            for s in c.get("stats", []):
                try:
                    v = float(str(s.get("value", s.get("displayValue"))).replace(",", ""))
                    flat.setdefault(key + s["name"], v)
                    flat[key + c.get("name", "") + "." + s["name"]] = v   # 'sacks' means two things: passing vs defensive
                except (TypeError, ValueError):
                    pass
    return flat


def espn_teams(lg):
    path = "college-football" if lg == "cfb" else "nfl"
    extra = "&limit=1000" if lg == "cfb" else "&limit=40"
    d = fetch(f"https://site.api.espn.com/apis/site/v2/sports/football/{path}/teams?{extra[1:]}", f"espn-{lg}-teams-all.json", 24 * 7)
    out = []
    for sp in d.get("sports", []):
        for lgx in sp.get("leagues", []):
            for t in lgx.get("teams", []):
                t = t["team"]
                out.append(dict(id=t["id"], loc=t.get("location", ""), nick=t.get("name", ""),
                                name=t.get("displayName", ""), short=t.get("shortDisplayName", ""), abbr=t.get("abbreviation", "")))
    return out


def from_espn(flat):
    """ESPN season totals in our keys (named team only)."""
    g = flat.get("teamGamesPlayed") or flat.get("gamesPlayed") or 0
    m = dict(g=g, points=flat.get("totalPoints"), points_allowed=flat.get("opp_totalPoints"),
             sacks=flat.get("defensive.sacks"), sacks_allowed=flat.get("passing.sacks"),
             giveaways=flat.get("totalGiveaways"), takeaways=flat.get("totalTakeaways"),
             penalties=flat.get("totalPenalties"), penalty_yds=flat.get("totalPenaltyYards"),
             tfl=flat.get("defensive.tacklesForLoss"), tfl_allowed=flat.get("opp_defensive.tacklesForLoss"),
             third_c=flat.get("thirdDownConvs"), third_a=flat.get("thirdDownAttempts"),
             third_allowed_c=flat.get("opp_thirdDownConvs"), third_allowed_a=flat.get("opp_thirdDownAttempts"),
             fourth_c=flat.get("fourthDownConvs"), fourth_a=flat.get("fourthDownAttempts"),
             rush_yds=flat.get("rushingYards"), pass_yds=flat.get("netPassingYards"), total_yds=flat.get("totalYards"),
             rush_yds_allowed=flat.get("opp_rushingYards"), pass_yds_allowed=flat.get("opp_netPassingYards"),
             total_yds_allowed=flat.get("opp_totalYards"),
             plays=flat.get("totalOffensivePlays"), plays_allowed=flat.get("opp_totalOffensivePlays"))
    return {k: v for k, v in m.items() if v is not None}


def nfl_table(season, teams):
    T = {}
    for t in teams:
        try:
            T[t["loc"] + " " + t["nick"]] = from_espn(espn_team_stats("nfl", t["id"], season))
        except Exception as ex:
            print(f"  ESPN {t['name']}: {ex}", file=sys.stderr)
    return T


def values(d, key):
    """(total, per game) for a stat, or a single rate."""
    g = d.get("g") or 0
    if key in ("third", "fourth", "third_allowed"):
        c, a = d.get(key + "_c"), d.get(key + "_a")
        return (100 * c / a,) if c is not None and a else ()
    if key == "ypp":
        return (d["total_yds"] / d["plays"],) if d.get("plays") else ()
    if key == "ypp_allowed":
        return (d["total_yds_allowed"] / d["plays_allowed"],) if d.get("plays_allowed") else ()
    v = d.get(key)
    if v is None:
        return ()
    return (v, v / g) if g else (v,)


def ranks(T, team, key, low):
    out = []
    vals = {t: values(d, key) for t, d in T.items()}
    mine = vals.get(team, ())
    for i, x in enumerate(mine):
        pool = [v[i] for v in vals.values() if len(v) > i]
        better = sum((v < x - 1e-9) if low else (v > x + 1e-9) for v in pool)
        ties = sum(abs(v - x) < 1e-9 for v in pool)
        out.append((better + 1, better + ties, len(pool)))
    return out


# ---------------------------------------------------------------- extraction
def sentences(text):
    text = re.sub(r"\s+", " ", text)
    t2 = re.sub(r"\b(vs|No|Nos|St|Jr|Sr|Jan|Feb|Mar|Apr|Aug|Sept|Sep|Oct|Nov|Dec)\.", lambda m: m.group(1) + "\u2024", text)
    return [s.replace("\u2024", ".") for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“@])", t2) if s.strip()]


def team_index(teams, table):
    """name variant -> table key, longest first so 'Iowa State' beats 'Iowa'."""
    idx = {}
    keys = set(table)
    for t in teams:
        key = next((k for k in (t["loc"], t["short"], t["loc"] + " " + t["nick"]) if k in keys), None)
        if not key:
            continue
        for v in {t["loc"], t["short"], t["name"], t["nick"] if len(t["nick"]) > 4 else ""}:
            if v and len(v) >= 3 and v.lower() not in ("state", "team"):
                idx.setdefault(v, key)
    return sorted(idx.items(), key=lambda kv: -len(kv[0]))


def find_teams(s, idx):
    hits, taken = [], []
    for name, key in idx:
        for m in re.finditer(r"(?<![\w'])" + re.escape(name) + r"(?:'s|’s)?(?![\w])", s):
            if any(a <= m.start() < b for a, b in taken):
                continue
            taken.append((m.start(), m.end())); hits.append((m.start(), key))
    return sorted(hits)


STAT_RE = [(k, re.compile(r"\b(?:" + "|".join(ph) + r")\b", re.I)) for k, (ph, _, _) in STATS.items()]
NUM = r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?)"
RANK_PATS = [
    (re.compile(r"(?:No\.|#)\s?(\d{1,3})\s+(?:in\s+)?(?:the\s+(?:country|nation)\s+in\s+)?(fewest|most|least)?\s*", re.I), "rank"),
    (re.compile(r"\b(\d{1,3})(?:st|nd|rd|th)\s+in\s+(?:the\s+(?:country|nation)\s+in\s+)?(fewest|most|least)?\s*", re.I), "rank"),
    (re.compile(r"\b(?:ranks?|ranked)\s+(\d{1,3})(?:st|nd|rd|th)?\s+(?:in\s+)?(fewest|most|least)?\s*", re.I), "rank"),
    (re.compile(r"\btop[- ](\d{1,3})\s+in\s+(fewest|most|least)?\s*", re.I), "top"),
    (re.compile(r"\b(?:led|leads|leading)\s+the\s+(?:nation|country|league|NFL|FBS)\s+in\s+(fewest|most|least)?\s*", re.I), "led"),
]


def stat_at(s, pos, window=55):
    seg = s[pos:pos + window]
    best = None
    for k, rx in STAT_RE:
        m = rx.search(seg)
        if m and (best is None or m.start() < best[1] or (m.start() == best[1] and len(m.group(0)) > best[2])):
            best = (k, m.start(), len(m.group(0)))
    return best


def clause(s, a, b):
    """The clause around a claim: back to the last comma or semicolon, on to the next one.
    A wider window let 'TFLs allowed' in one item turn the next item's third downs
    into third downs allowed."""
    lo = max(s.rfind(",", 0, a), s.rfind(";", 0, a), s.rfind(" and ", 0, a) + 4 if " and " in s[:a] else -1)
    hi = [i for i in (s.find(",", b), s.find(";", b), s.find(".", b)) if i >= 0]
    return s[lo + 1 if lo >= 0 else max(0, a - 40):min(hi) if hi else b + 12]


def adjust(key, ctx):
    """'allowed' and 'defense' turn an offensive stat into its against version."""
    if key.endswith("_allowed"):
        return key
    if ALLOWED.search(ctx) or (DEFENSE.search(ctx) and key in ("points", "rush_yds", "pass_yds", "total_yds", "ypp", "third")):
        if key in ("points", "rush_yds", "pass_yds", "total_yds", "ypp", "third"):
            return key + "_allowed"
        if key == "sacks" and re.search(r"allow|given up|gave up", ctx, re.I):
            return "sacks_allowed"
    return key


def low_for(key, word):
    if word:
        return word.lower() in ("fewest", "least")
    if key in STATS:
        return STATS[key][2]
    return not STATS.get(key.replace("_allowed", ""), (None, None, False))[2]   # derived 'against' stat: fewer is better


def team_for(s, pos, hits, carry):
    before = [k for p, k in hits if p < pos]
    if before:
        return before[-1], False
    if hits:
        return hits[0][1], True
    return carry, True


PLAYER = re.compile(r"((?:[A-Z][a-z'.]+|[A-Z]{1,2}\.?[A-Z]?\.?)(?:\s[A-Z][A-Za-z'.-]+)+)(?:'s|’s)?\s+(?:has|had|have|with|made|recorded|leads|led|posted|ran for|threw for|caught)?\s*(?:a\s+(?:career|season)[- ]high\s+(?:of\s+)?)?$")


def extract(text, idx):
    claims, carry = [], None
    for s in sentences(text):
        hits = find_teams(s, idx)
        used = set()
        for rx, kind in RANK_PATS:
            for m in rx.finditer(s):
                st = stat_at(s, m.end())
                if not st or st[1] > 25 or any(a <= m.start() < b or a < m.end() <= b for a, b in used):
                    continue   # "ranks 30th in" matches two patterns: count it once
                team, inferred = team_for(s, m.start(), hits, carry)
                key = adjust(st[0], clause(s, m.start(), m.end() + st[1] + st[2]))
                n = None if kind == "led" else int(m.group(1))
                word = m.group(m.lastindex) if m.lastindex and not m.group(m.lastindex).isdigit() else None
                claims.append(dict(kind=kind, n=n, key=key, low=low_for(key, word), team=team, inferred=inferred,
                                   quote=s[max(0, m.start() - 30):m.end() + st[1] + st[2]].strip()))
                used.add((m.start(), m.end() + st[1] + st[2]))
        for m in re.finditer(r"\bin\s+(?:" + "|".join(p for ph, _, _ in STATS.values() for p in ph) + r")\s+with\s+" + NUM, s, re.I):
            st = stat_at(s, m.start() + 3, 40)
            if st:
                team, inferred = team_for(s, m.start(), hits, carry)
                claims.append(dict(kind="value", v=float(m.group(1).replace(",", "")), pct=False, key=st[0], team=team,
                                   inferred=inferred, quote=s[max(0, m.start() - 40):m.end()].strip()))
                used.add((m.end() - len(m.group(1)), m.end()))   # "led the nation in sacks with 51"
        for m in re.finditer(NUM + r"(%| percent)?\s+", s):
            if any(a <= m.start() < b for a, b in used):
                continue
            if re.match(r"\s*[-–—]\s*\d", s[m.end() - 1:m.end() + 3]) or re.search(r"[-–—]\s*$", s[:m.start()]):
                continue   # a score or record: the score pass handles it
            st = stat_at(s, m.end(), 30)
            if not st or st[1] > 12:
                continue
            team, inferred = team_for(s, m.start(), hits, carry)
            pm = PLAYER.search(s[max(0, m.start() - 45):m.start()])
            if pm and not find_teams(pm.group(1), idx) and not pm.group(1).startswith(("The ", "Since ", "In ", "On ")):
                claims.append(dict(kind="player", team=None, inferred=True,
                                   quote=s[max(0, m.start() - 45):m.end() + st[1] + st[2]].strip()))
                continue   # "David Bailey has 13 sacks" is a player's line, not the team's
            key = adjust(st[0], clause(s, m.start(), m.end() + st[1] + st[2]))
            v = float(m.group(1).replace(",", ""))
            pct = bool(m.group(2)) or STATS.get(key.replace("_allowed", ""), ("", "count"))[1] == "pct"
            claims.append(dict(kind="value", v=v, pct=pct, key=key, team=team, inferred=inferred,
                               quote=s[max(0, m.start() - 30):m.end() + st[1] + st[2]].strip()))
        if hits:
            carry = hits[-1][1]
    return claims


# ---------------------------------------------------------------- judging
def judge(c, T, second, lg):
    if c["kind"] == "player":
        return "UNCHECKED", "a player's line: player stats are not in this version"
    team = c["team"]
    if not team or team not in T:
        return "UNCHECKED", "no team we can tie it to"
    d = T[team]
    vals = values(d, c["key"])
    if not vals:
        return "UNCHECKED", f"no {c['key']} in the feed"
    src2 = ""
    if c["kind"] == "value":
        v = c["v"]
        tol = lambda x: max(0.051 if x < 20 else 0.51, abs(x) * 0.005)
        hit = [i for i, x in enumerate(vals) if abs(x - v) <= tol(x)]
        shown = " / ".join(f"{x:.3g}" if x < 100 else f"{x:,.0f}" for x in vals)
        if second is not None:
            v2 = values(second, c["key"])
            if v2:
                hit2 = [i for i, x in enumerate(v2) if abs(x - v) <= tol(x)]
                src2 = f"; second feed {' / '.join(f'{x:.3g}' if x < 100 else f'{x:,.0f}' for x in v2)}"
                if bool(hit) != bool(hit2):
                    return "CHECK", f"feeds disagree: {team} {c['key']} {shown}{src2}"
        what = "(total / a game)" if len(vals) == 2 else ""
        if hit:
            return "OK", f"{team} {c['key']} {shown} {what}{src2}"
        return ("CHECK" if c["inferred"] else "OFF"), f"{team} {c['key']} is {shown} {what}, not {v:g}{src2}"
    rk = ranks(T, team, c["key"], c["low"])
    shown = ", ".join(f"{a}{'' if a == b else f'-{b}'} of {n}" for a, b, n in rk)
    label = f"{team} {c['key']} ({'fewest' if c['low'] else 'most'} = 1): rank {shown} {'(total, a game)' if len(rk) == 2 else ''}"
    if c["kind"] == "led":
        ok = any(a == 1 for a, b, n in rk)
    elif c["kind"] == "top":
        ok = any(a <= c["n"] for a, b, n in rk)
    else:
        ok = any(a - 1 <= c["n"] <= b + 1 for a, b, n in rk)
    if ok:
        return "OK", label
    return ("CHECK" if c["inferred"] else "OFF"), label


def score_pass(text, lg, season, asof):
    import check_scores as cs
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(text)
        path = f.name
    start = dt.date(season, 8, 20) if lg == "cfb" else dt.date(season, 9, 1)
    end = min(asof, dt.date(season + 1, 2, 15))
    games, d = [], start
    while d <= end:
        games += cs.espn_day(lg, d)
        d += dt.timedelta(days=1)
    seen = {}
    res = cs.verify(cs.units(path), games, seen, end)
    xc = cs.cross_check(list(seen.values()))
    os.unlink(path)
    return res, xc, len(games)


def main():
    ap = argparse.ArgumentParser(description="Fact-check a pasted column against the feeds.")
    ap.add_argument("file", help="the pasted column (a file outside the repo), or - for stdin")
    ap.add_argument("--league", choices=["cfb", "nfl"], required=True)
    ap.add_argument("--season", type=int)
    ap.add_argument("--asof", help="YYYY-MM-DD the column was written (default today)")
    ap.add_argument("--no-scores", action="store_true", help="skip the score/record pass (it fetches the whole season)")
    ap.add_argument("--json", action="store_true", help="print checks in the claims-ledger shape")
    a = ap.parse_args()
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    asof = dt.date.fromisoformat(a.asof) if a.asof else dt.date.today()
    season = a.season or (asof.year if asof.month >= 8 else asof.year - 1)
    teams = espn_teams(a.league)
    T = cfb_table(season, asof) if a.league == "cfb" else nfl_table(season, teams)
    idx = team_index(teams, T)
    byloc = {}
    for t in teams:
        for k in (t["loc"], t["short"], t["loc"] + " " + t["nick"]):
            byloc.setdefault(k, t["id"])
    out = []
    for c in extract(text, idx):
        second = None
        if a.league == "cfb" and c.get("team") in byloc:
            try:
                second = from_espn(espn_team_stats("cfb", byloc[c["team"]], season))
            except Exception:
                second = None
        v, why = judge(c, T, second, a.league)
        out.append((v, c["quote"], why, "CFBD box scores + ESPN team stats" if a.league == "cfb" else "ESPN team stats (one feed)"))
    if not a.no_scores:
        res, xc, n = score_pass(text, a.league, season, asof)
        for v, num, quote, why in res:
            if v == "NOTE":
                continue
            out.append((v, quote or num, f"{num} {why}", "ESPN scoreboard + second feed"))
        for v, g, why in xc:
            if v == "DISAGREE":
                out.append(("CHECK", g["name"], f"feeds disagree: {why}", "second feed"))
    order = {"OFF": 0, "WRONG": 0, "RECORD?": 1, "CHECK": 2, "OK": 3, "UNCHECKED": 4}
    out.sort(key=lambda r: order.get(r[0], 5))
    if a.json:
        print(json.dumps([[q[:90], f"{v}: {w}", s] for v, q, w, s in out], ensure_ascii=False, indent=1))
    else:
        print(f"column check, {a.league.upper()} {season}, as of {asof}: {len(T)} teams in the stat table")
        for v, q, w, s in out:
            print(f"  {v:<9} {w}")
            if v not in ("OK",):
                print(f"            “…{q[:90]}…”")
        bad = sum(r[0] in ("OFF", "WRONG", "RECORD?") for r in out)
        print(f"  {sum(r[0] == 'OK' for r in out)} verified, {bad} off, {sum(r[0] == 'CHECK' for r in out)} to look at, "
              f"{sum(r[0] == 'UNCHECKED' for r in out)} not checkable")
        print("  Not covered: play-by-play details, rankings at kickoff, bowl fields, lines, dates and days off.")
    sys.exit(1 if any(r[0] in ("OFF", "WRONG", "RECORD?") for r in out) else 0)


if __name__ == "__main__":
    main()
