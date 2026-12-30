#!/usr/bin/env python3
"""Build and publish the Sunday Edition with no human in the loop.

Set by the editor 2026-12-27, after Sundays 12/20 and 12/27 both went out
empty: "We can't miss any more Sundays. So the Sunday edition needs to be an
auto make." The cloud routine that used to write it could not reach the score
feeds (issue #49); this runs in GitHub Actions, which can.

What the edition carries, every week (his list):
  * the week's big games, each with the stat that jumped out of it
  * where we were right and where we were wrong (graded from the forecast log,
    data/watercooler/predictions.jsonl -- a forecast that is not logged there
    cannot be graded here, so log every one)
  * how surprised to be: the upset arithmetic, with a figure
  * what to watch today, and the week's issues
  * an apology line, automatically, when an earlier Sunday was missed
It is meant to be a coffee read: short sentences, counts not rates.

A hand-polished draft wins: if queue/sunday-NNN.html exists and passes
sunday_ready.py, it is published as written. A missing hand draft is never a
reason to skip a Sunday.

    python3 scripts/sunday_auto.py --preview /tmp/sunday.html   # build only
    python3 scripts/sunday_auto.py --publish                     # Sunday run
    python3 scripts/sunday_auto.py --publish --date 2027-01-03   # a given Sunday

Every number is read from ESPN at run time (scores, lines, box scores); the score
check then confirms each score against a second feed before anything publishes.
"""
import argparse
import datetime as dt
import html
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
os.chdir(REPO)
sys.path.insert(0, str(REPO / "scripts"))

ESPN = "https://site.api.espn.com/apis/site/v2/sports/{path}"
LEAGUES = {  # path, label, spread sd (house convention), short name
    "nfl": ("football/nfl", "NFL", 13.5, "NFL"),
    "cfb": ("football/college-football", "College football", 16.5, "college"),
}
LEDGER = REPO / "data/watercooler/predictions.jsonl"
TEMPLATE = REPO / "reserve/sunday-recap-template.html"
UA = {"User-Agent": "the-sports-page-sunday/1.0"}


# --------------------------------------------------------------------------- feeds
def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 -- retry any network fault
            if i == tries - 1:
                raise RuntimeError(f"feed failed: {url}: {e}") from e
            time.sleep(2 * (i + 1))


def scoreboard(lg, day):
    path = LEAGUES[lg][0]
    q = f"dates={day:%Y%m%d}&limit=200"
    if lg == "cfb":
        q += "&groups=80"  # major college only
    return get(ESPN.format(path=f"{path}/scoreboard?{q}")).get("events", [])


def summary(lg, eid):
    return get(ESPN.format(path=f"{LEAGUES[lg][0]}/summary?event={eid}"))


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def esc(s):
    return html.escape(str(s), quote=False)


def count_in_100(p):
    return int(round(100 * p))


# --------------------------------------------------------------------------- games
def week_games(sunday):
    """Every completed game from last Sunday through yesterday, with its line."""
    start = sunday - dt.timedelta(days=7)
    seen, games = set(), []
    for lg in LEAGUES:
        for k in range(7):
            day = start + dt.timedelta(days=k)
            for e in scoreboard(lg, day):
                c = e["competitions"][0]
                if e["id"] in seen or not c["status"]["type"].get("completed"):
                    continue
                local = dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")) - dt.timedelta(hours=5)
                if not (start <= local.date() < sunday):
                    continue
                seen.add(e["id"])
                teams = {t["homeAway"]: t for t in c["competitors"]}
                note = (c.get("notes") or [{}])[0].get("headline", "") if c.get("notes") else ""
                games.append({
                    "lg": lg, "id": e["id"], "date": local.date(), "note": note,
                    "home": teams["home"]["team"]["displayName"], "away": teams["away"]["team"]["displayName"],
                    "home_ab": teams["home"]["team"]["abbreviation"], "away_ab": teams["away"]["team"]["abbreviation"],
                    "home_n": short_name(lg, teams["home"]["team"]), "away_n": short_name(lg, teams["away"]["team"]),
                    "hs": int(teams["home"].get("score") or 0), "as": int(teams["away"].get("score") or 0),
                    "hrank": (teams["home"].get("curatedRank") or {}).get("current"),
                    "arank": (teams["away"].get("curatedRank") or {}).get("current"),
                })
    for g in games:  # the line and the box score live in the summary
        try:
            s = summary(g["lg"], g["id"])
        except RuntimeError:
            s = {}
        g["sum"] = s
        pc = [p for p in (s.get("pickcenter") or []) if p.get("spread") is not None]
        if pc:
            spread = float(pc[0]["spread"])  # home spread, negative = home favored
            g["p_home"] = phi(-spread / LEAGUES[g["lg"]][2])
            g["spread"] = spread
        time.sleep(0.15)
    return [g for g in games if g["hs"] != g["as"]]


def short_name(lg, team):
    """'the Lions' for a pro club, 'Illinois' for a school: how a fan says it."""
    if lg == "nfl":
        return "the " + team.get("name", team.get("displayName", ""))
    return team.get("location") or team.get("shortDisplayName") or team.get("displayName", "")


def cap(s):
    return s[:1].upper() + s[1:]


def plural(g, side):
    return g["lg"] == "nfl"


def winner_side(g):
    return "home" if g["hs"] > g["as"] else "away"


def p_winner(g):
    if "p_home" not in g:
        return None
    return g["p_home"] if winner_side(g) == "home" else 1 - g["p_home"]


def nfl_odds():
    try:
        d = json.loads((REPO / "data/nfl-odds.json").read_text())
        return {t["name"]: t for t in d["teams"]}
    except (OSError, KeyError, ValueError):
        return {}


def importance(g, odds):
    note = g["note"].lower()
    if "playoff" in note or "championship" in note or "super bowl" in note:
        return 1.0
    if g["lg"] == "cfb":
        ranks = [r for r in (g["hrank"], g["arank"]) if r and r <= 25]
        base = 0.9 if len(ranks) == 2 else 0.6 if ranks else 0.15
        return max(base, 0.4) if "bowl" in note else base
    w = 0.2
    for side in ("home", "away"):
        nick = g[side].split()[-1]
        t = odds.get(nick)
        if t:
            po, dv = t.get("po", 0), t.get("dv", 0)
            w = max(w, 0.3 + 0.7 * max(4 * po * (1 - po), 4 * dv * (1 - dv)))
    return w


def pick_big(games, odds, per_league=3):
    out = []
    for lg in LEAGUES:
        pool = [g for g in games if g["lg"] == lg]
        for g in pool:
            pw = p_winner(g)
            surprise = 0.5 if pw is None else 1 - pw
            close = 1 / (1 + abs(g["hs"] - g["as"]) / 7)
            g["score"] = importance(g, odds) * (0.4 + surprise + 0.3 * close)
        out += sorted(pool, key=lambda g: -g["score"])[:per_league]
    return sorted(out, key=lambda g: (g["date"], g["lg"]))


# --------------------------------------------------------------------------- the stat that jumped out
def stats(g):
    out = {}
    for t in (g.get("sum", {}).get("boxscore") or {}).get("teams", []):
        ab = t["team"]["abbreviation"]
        out[ab] = {s["name"]: s.get("displayValue", "") for s in t.get("statistics", [])}
    return out


def num(x):
    try:
        return float(str(x).split("-")[0])
    except ValueError:
        return None


def frac(x):
    m = re.match(r"(\d+)-(\d+)", str(x))
    return (int(m.group(1)), int(m.group(2))) if m else None


def leader_line(g, side):
    team_ab = g[f"{side}_ab"]
    for blk in g.get("sum", {}).get("leaders") or []:
        if blk.get("team", {}).get("abbreviation") != team_ab:
            continue
        for cat in blk.get("leaders", []):
            if cat.get("name") in ("passingYards", "rushingYards") and cat.get("leaders"):
                ld = cat["leaders"][0]
                name = ld.get("athlete", {}).get("displayName")
                val = ld.get("displayValue", "")
                if name and val:
                    return f"{esc(name)} led the way: {esc(readable_line(val))}."
    return ""


def readable_line(val):
    """ESPN's '19/26, 167 YDS, 2 TD' -> '19 of 26 passing, 167 yards, 2 touchdowns'."""
    parts = []
    for bit in [b.strip() for b in val.split(",")]:
        m = re.fullmatch(r"(\d+)/(\d+)", bit)
        if m:
            parts.append(f"{m.group(1)} of {m.group(2)} passing")
            continue
        m = re.fullmatch(r"(\d+) (CAR|YDS|TD|INT|REC)", bit)
        if m:
            n, u = int(m.group(1)), m.group(2)
            word = {"CAR": "carries", "YDS": "yards", "TD": "touchdowns", "INT": "interceptions", "REC": "catches"}[u]
            if n == 1:
                word = word[:-1] if word != "carries" else "carry"
            parts.append(f"{n} {word}")
            continue
        parts.append(bit)
    return ", ".join(parts)


def game_note(g):
    w = winner_side(g)
    l = "away" if w == "home" else "home"
    W, L = g[f"{w}_n"], g[f"{l}_n"]
    ws, ls = g["hs" if w == "home" else "as"], g["hs" if l == "home" else "as"]
    pw = p_winner(g)
    lines = []
    if pw is None:
        lines.append(f"{esc(cap(W))} beat {esc(L)} {ws}&ndash;{ls}.")
    elif pw < 0.5:
        lines.append(f"{esc(cap(W))} beat {esc(L)} {ws}&ndash;{ls} as the underdog. The line gave {esc(W)} "
                     f"about {count_in_100(pw)} chances in 100.")
    elif pw >= 0.8:
        lines.append(f"{esc(cap(W))} beat {esc(L)} {ws}&ndash;{ls}, as expected: about {count_in_100(pw)} in 100 before kickoff.")
    else:
        lines.append(f"{esc(cap(W))} beat {esc(L)} {ws}&ndash;{ls}. The line had {esc(W)} winning about {count_in_100(pw)} times in 100.")
    st = stats(g)
    sw, sl = st.get(g[f"{w}_ab"], {}), st.get(g[f"{l}_ab"], {})
    yw, yl = num(sw.get("totalYards")), num(sl.get("totalYards"))
    tw, tl = num(sw.get("turnovers")), num(sl.get("turnovers"))
    dw, dl = frac(sw.get("thirdDownEff")), frac(sl.get("thirdDownEff"))
    if yw is not None and yl is not None:
        gap = yw - yl
        if gap <= -40:
            s = f"Here&rsquo;s the stat that jumps out: {esc(L)} out-gained {esc(W)} {yl:.0f} yards to {yw:.0f} and still lost."
            if tw is not None and tl is not None and tl > tw:
                s += f" The turnovers went the other way, {tl:.0f} to {tw:.0f}."
            lines.append(s)
        elif gap >= 150:
            s = f"It wasn&rsquo;t close on the field either: {yw:.0f} yards to {yl:.0f}."
            fw, fl = num(sw.get("firstDowns")), num(sl.get("firstDowns"))
            if fw is not None and fl is not None:
                s = s[:-1] + f", and {fw:.0f} first downs to {fl:.0f}."
            lines.append(s)
        elif tw is not None and tl is not None and tl - tw >= 2:
            lines.append(f"Turnovers decided it: {esc(L)} gave the ball away {tl:.0f} times, {esc(W)} {tw:.0f}.")
        elif dw and dl and dw[1] and dl[1] and abs(dw[0] / dw[1] - dl[0] / dl[1]) >= 0.15:
            lines.append(f"The yards were close, {yw:.0f} to {yl:.0f}. Third downs were not: {esc(W)} converted "
                         f"{dw[0]} of {dw[1]}, {esc(L)} {dl[0]} of {dl[1]}.")
        else:
            lines.append(f"The box score was nearly even: {yw:.0f} yards to {yl:.0f}.")
    ld = leader_line(g, w)
    if ld:
        lines.append(ld)
    return " ".join(lines)


def game_title(g):
    w = winner_side(g)
    l = "away" if w == "home" else "home"
    ws, ls = g["hs" if w == "home" else "as"], g["hs" if l == "home" else "as"]
    tag = g["note"] or ("NFL" if g["lg"] == "nfl" else "College football")
    return f"{esc(g[w])} {ws}, {esc(g[l])} {ls} <span style=\"font-family:'Roboto Mono',monospace;font-size:.72rem;color:var(--muted)\">&middot; {esc(tag)} &middot; {g['date']:%a %b %-d}</span>"


# --------------------------------------------------------------------------- upset arithmetic
def poibin(ps):
    d = [1.0]
    for p in ps:
        n = [0.0] * (len(d) + 1)
        for k, v in enumerate(d):
            n[k] += v * (1 - p)
            n[k + 1] += v * p
        d = n
    return d


def quant(d, a):
    c = 0.0
    for k, v in enumerate(d):
        c += v
        if c >= a:
            return k
    return len(d) - 1


def upset_rows(games):
    rows = []
    groups = [(LEAGUES[lg][1], [g for g in games if g["lg"] == lg]) for lg in LEAGUES]
    groups.append(("Every game", games))
    for name, gs in groups:
        gs = [g for g in gs if p_winner(g) is not None and g.get("spread") not in (0, 0.0)]
        if len(gs) < 3:
            continue
        ps = [min(g["p_home"], 1 - g["p_home"]) for g in gs]
        act = sum(1 for g in gs if p_winner(g) < 0.5)
        d = poibin(ps)
        n = len(gs)
        rows.append({"name": name, "n": n, "exp": sum(ps), "act": act,
                     "lo": quant(d, .025), "hi": quant(d, .975),
                     "p_le": sum(d[:act + 1]), "p_ge": sum(d[act:])})
    if len(rows) == 2 and rows[0]["n"] == rows[1]["n"]:
        rows = rows[:1]  # one league only: "every game" would repeat it
    return rows


def figure(rows):
    """Upsets per 100 games: the range the lines allow against what happened."""
    if not rows:
        return ""
    x0, x1, vmax = 260, 730, 70
    X = lambda v: x0 + (x1 - x0) * v / vmax  # noqa: E731
    mono = "font-family=\"'Roboto Mono',monospace\""
    serif = "font-family=\"'Libre Baskerville',serif\""
    h = 70 + 72 * len(rows) + 40
    s = [f'<svg class="chart" viewBox="0 0 760 {h}" width="760" height="{h}" role="img" '
         f'aria-label="Upsets per 100 games: the range the lines allow against what happened">',
         f'<rect width="760" height="{h}" fill="#f5f0e8"/>']
    ybot = 48 + 72 * len(rows)
    for v in range(0, 71, 10):
        s.append(f'<line x1="{X(v):.1f}" y1="48" x2="{X(v):.1f}" y2="{ybot}" stroke="#e0d8c5" stroke-width="1"/>')
        s.append(f'<text x="{X(v):.1f}" y="{ybot + 18}" {mono} font-size="11" fill="#6b5f4b" text-anchor="middle">{v}</text>')
    s.append(f'<text x="{(x0 + x1) / 2:.0f}" y="{ybot + 35}" {mono} font-size="10.5" fill="#6b5f4b" text-anchor="middle">upsets per 100 games</text>')
    s.append(f'<rect x="{x0}" y="17" width="18" height="10" fill="#2c4a6e" fill-opacity=".22" stroke="#2c4a6e"/>'
             f'<text x="{x0 + 24}" y="26" {mono} font-size="11" fill="#2c4a6e">what the lines allow, 95 in 100</text>')
    s.append(f'<circle cx="566" cy="22" r="5.5" fill="#b83a1e"/><text x="578" y="26" {mono} font-size="11" fill="#b83a1e">what happened</text>')
    for i, r in enumerate(rows):
        y = 95 + i * 72
        n = r["n"]
        lo, hi, ex, ac = (100 * r[k] / n for k in ("lo", "hi", "exp", "act"))
        up = "upset" if r["act"] == 1 else "upsets"
        s.append(f'<text x="12" y="{y - 4}" {serif} font-size="13" font-weight="700" fill="#1a1208">{esc(r["name"])}</text>')
        s.append(f'<text x="12" y="{y + 14}" {mono} font-size="11" fill="#6b5f4b">{n} games &#183; {r["act"]} {up}</text>')
        s.append(f'<rect x="{X(lo):.1f}" y="{y - 7}" width="{max(X(hi) - X(lo), 2):.1f}" height="14" fill="#2c4a6e" fill-opacity=".22" stroke="#2c4a6e" stroke-width="1"/>')
        for v in (lo, hi):
            s.append(f'<line x1="{X(v):.1f}" y1="{y - 11}" x2="{X(v):.1f}" y2="{y + 11}" stroke="#2c4a6e" stroke-width="1.6"/>')
        s.append(f'<line x1="{X(ex):.1f}" y1="{y - 11}" x2="{X(ex):.1f}" y2="{y + 11}" stroke="#2c4a6e" stroke-width="3"/>')
        s.append(f'<text x="{X(ex):.1f}" y="{y - 16}" {mono} font-size="11" fill="#2c4a6e" text-anchor="middle">expected {ex:.0f}</text>')
        s.append(f'<circle cx="{X(min(ac, vmax)):.1f}" cy="{y}" r="6.5" fill="#b83a1e" stroke="#f5f0e8" stroke-width="1.5"/>')
        s.append(f'<text x="{X(min(ac, vmax)):.1f}" y="{y + 27}" {mono} font-size="11" font-weight="600" fill="#b83a1e" text-anchor="middle">actual {ac:.0f}</text>')
    s.append("</svg>")
    return ('  <figure style="margin:1.4rem 0">\n' + "\n".join(s) +
            '\n  <figcaption style="font-size:.82rem;color:var(--muted);margin-top:.4rem">Each game&rsquo;s chance comes '
            'from its point spread through a bell curve (13.5 points wide for the NFL, 16.5 for college). The band is every '
            'count of upsets the lines allow, middle 95 in 100; a dot inside it is an ordinary week.</figcaption>\n  </figure>\n')


# --------------------------------------------------------------------------- the forecast log
def _winner_of(eid):
    for lg in LEAGUES:
        try:
            s = summary(lg, eid)
        except RuntimeError:
            continue
        comp = s.get("header", {}).get("competitions", [{}])[0]
        if not comp.get("status", {}).get("type", {}).get("completed"):
            if comp:
                return None
            continue
        cs = comp.get("competitors", [])
        if len(cs) == 2:
            a, b = cs
            win = a if int(a.get("score", 0)) > int(b.get("score", 0)) else b
            t = win["team"]
            return {t.get("displayName", ""), t.get("shortDisplayName", ""), t.get("location", ""), t.get("abbreviation", "")}
    return None


def _season_outcome(rule):
    """A season-long NFL call (playoffs, No. 1 seed, Super Bowl) from ESPN's own feeds.
    True / False once it is settled, None while it is not. Added 2026-12-28 for the
    playoff-odds forecasters (The Athletic, ESPN FPI, the crowd)."""
    season, team, market = rule.get("season"), rule.get("team"), rule.get("market")
    if market in ("playoffs", "top_seed"):
        d = get(f"https://site.api.espn.com/apis/v2/sports/football/nfl/standings?season={season}")
        seeds, games = {}, []
        for conf in d.get("children", []):
            for e in conf["standings"]["entries"]:
                st = {x["name"]: x for x in e["stats"]}
                games.append(sum(float(st.get(k, {}).get("value") or 0) for k in ("wins", "losses", "ties")))
                seeds[e["team"]["shortDisplayName"]] = float(st.get("playoffSeed", {}).get("value") or 99)
        if not games or min(games) < 17 or team not in seeds:      # the regular season is not over
            return None
        return seeds[team] <= (7 if market == "playoffs" else 1)
    if market == "below_500":   # editor's Jets call, 2026-12-30: a losing record (ties count half)
        d = get(f"https://site.api.espn.com/apis/v2/sports/football/nfl/standings?season={season}")
        games, rec = [], {}
        for conf in d.get("children", []):
            for e in conf["standings"]["entries"]:
                st = {x["name"]: float(x.get("value") or 0) for x in e["stats"] if x["name"] in ("wins", "losses", "ties")}
                games.append(sum(st.values()))
                rec[e["team"]["shortDisplayName"]] = st
        if not games or min(games) < 17 or team not in rec:
            return None
        r = rec[team]
        return r.get("wins", 0) + 0.5 * r.get("ties", 0) < r.get("losses", 0) + 0.5 * r.get("ties", 0)
    if market == "title":
        sb = get(ESPN.format(path=f"{LEAGUES['nfl'][0]}/scoreboard?seasontype=3&week=5&dates={season}")).get("events", [])
        for e in sb:
            c = e["competitions"][0]
            if not c["status"]["type"].get("completed"):
                return None
            return any(t.get("winner") and t["team"]["shortDisplayName"] == team for t in c["competitors"])
        return None
    return None


def _game_line(eid, rule):
    """A call about one game's numbers rather than its winner, from ESPN's summary.
    True / False once the game is final, None before. Added 2026-12-29 for columnists'
    calls (a high- or low-scoring game, a first-half margin, one runner's yards).
    rule: {"type": "game_line", "stat": "total" | "half_margin" | "rush_yds",
           "op": "over" | "under", "value": number, "team": location (half_margin: that
           team's halftime score minus the other's), "player": name (rush_yds)}"""
    for lg in LEAGUES:
        try:
            s = summary(lg, eid)
        except RuntimeError:
            continue
        comp = s.get("header", {}).get("competitions", [{}])[0]
        if not comp:
            continue
        if not comp.get("status", {}).get("type", {}).get("completed"):
            return None
        cs = comp.get("competitors", [])
        stat = rule.get("stat")
        if stat == "total":
            x = sum(int(c.get("score", 0)) for c in cs)
        elif stat == "half_margin":
            half = {c["team"].get("location"): sum(int(float(l.get("displayValue") or 0)) for l in c.get("linescores", [])[:2]) for c in cs}
            me = rule["team"]
            x = half[me] - sum(v for k, v in half.items() if k != me)
        elif stat == "rush_yds":
            key = lambda n: re.sub(r"[^a-z]", "", n.lower())
            want = key(rule["player"]); x = 0
            for t in s.get("boxscore", {}).get("players", []):
                for st in t.get("statistics", []):
                    if st.get("name") == "rushing":
                        i = st["keys"].index("rushingYards")
                        for a in st.get("athletes", []):
                            if key(a["athlete"]["displayName"]) == want:
                                x = int(a["stats"][i])
        else:
            return None
        return x > rule["value"] if rule.get("op") == "over" else x < rule["value"]
    return None


def grade_ledger(sunday, write=True):
    """Grade every logged forecast that has resolved. Returns (graded_now, pending)."""
    if not LEDGER.exists():
        return [], []
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()]
    graded, pending, changed = [], [], False
    for r in rows:
        if r.get("outcome") not in (None, "None", ""):
            if r.get("graded_on") and r["graded_on"] >= f"{sunday - dt.timedelta(days=7)}":
                graded.append(r)
            continue
        if r.get("resolves", "9999") >= f"{sunday}":
            pending.append(r)
            continue
        rule = r.get("rule") or {}
        if rule.get("type") == "count_wins":
            wins, done = 0, True
            for eid, team in zip(str(r["espn_id"]).split(","), rule["teams"]):
                w = _winner_of(eid.strip())
                if w is None:
                    done = False
                    break
                wins += team in w
            if not done:
                pending.append(r)
                continue
            hit = wins > rule.get("miss_if_le", -1)
            r["outcome"] = f"{wins} of {len(rule['teams'])}"
            r["hit"] = hit
        elif rule.get("type") == "game_line":
            hit = _game_line(str(r.get("espn_id", "")).strip(), rule)
            if hit is None:
                pending.append(r)
                continue
            p = float(r.get("chance") or 0.5)
            r["outcome"] = "yes" if hit else "no"
            r["hit"] = hit
            r["brier"] = round((1 - p) ** 2 if hit else p ** 2, 4)
        elif rule.get("type") == "nfl_season":
            try:
                hit = _season_outcome(rule)
            except RuntimeError:
                hit = None
            if hit is None:
                pending.append(r)
                continue
            p = float(r.get("chance") or 0.5)
            r["outcome"] = "yes" if hit else "no"
            r["hit"] = hit
            r["brier"] = round((1 - p) ** 2 if hit else p ** 2, 4)
        else:
            w = _winner_of(str(r.get("espn_id", "")).strip())
            if w is None:
                pending.append(r)
                continue
            hit = r.get("call") in w
            p = float(r.get("chance") or 0.5)
            r["outcome"] = "won" if hit else "lost"
            r["hit"] = hit
            r["brier"] = round((1 - p) ** 2 if hit else p ** 2, 4)
        r["graded_on"] = f"{sunday}"
        graded.append(r)
        changed = True
    if changed and write:
        LEDGER.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
    return graded, pending


# --------------------------------------------------------------------------- today and the week ahead
def today_card(sunday, odds):
    out = []
    for lg in ("nfl",):
        for e in scoreboard(lg, sunday):
            c = e["competitions"][0]
            if c["status"]["type"].get("completed"):
                continue
            o = (c.get("odds") or [{}])[0]
            teams = {t["homeAway"]: t["team"] for t in c["competitors"]}
            sp = o.get("spread")
            if sp is None:
                continue
            ph = phi(-float(sp) / LEAGUES[lg][2])
            fav = "home" if ph >= 0.5 else "away"
            pf = max(ph, 1 - ph)
            stakes = []
            for side in ("away", "home"):
                t = odds.get(teams[side]["displayName"].split()[-1])
                if not t:
                    continue
                po = t.get("po")
                if po is None:
                    continue
                if po >= 0.995:
                    stakes.append(f"{esc(teams[side]['shortDisplayName'])} are in")
                elif po <= 0.005:
                    stakes.append(f"{esc(teams[side]['shortDisplayName'])} are out")
                else:
                    stakes.append(f"{esc(teams[side]['shortDisplayName'])}: playoff chance {count_in_100(po)} in 100")
            kick = dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")) - dt.timedelta(hours=5)
            out.append({"name": f"{esc(teams['away']['shortDisplayName'])} at {esc(teams['home']['shortDisplayName'])}",
                        "time": f"{kick:%-I:%M}", "fav": esc(teams[fav]["abbreviation"]), "pf": pf,
                        "stakes": "; ".join(stakes) or "&mdash;"})
    return sorted(out, key=lambda r: r["pf"])


def week_ahead(sunday):
    out = []
    for k in range(1, 8):
        day = sunday + dt.timedelta(days=k)
        try:
            evs = scoreboard("cfb", day)
        except RuntimeError:
            continue
        for e in evs:
            c = e["competitions"][0]
            note = (c.get("notes") or [{}])[0].get("headline", "") if c.get("notes") else ""
            if not re.search(r"Playoff|Championship", note) or "TBD" in e.get("name", ""):
                continue
            local = dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")) - dt.timedelta(hours=5)
            o = (c.get("odds") or [{}])[0]
            teams = {t["homeAway"]: t["team"] for t in c["competitors"]}
            chance = ""
            if o.get("spread") is not None:
                ph = phi(-float(o["spread"]) / 16.5)
                fav = "home" if ph >= 0.5 else "away"
                chance = f"{esc(teams[fav]['abbreviation'])} {count_in_100(max(ph, 1 - ph))}"
            out.append({"name": f"{esc(teams['away']['shortDisplayName'])} vs. {esc(teams['home']['shortDisplayName'])}",
                        "when": f"{local:%a %-m/%-d}", "note": esc(note), "chance": chance or "&mdash;"})
        time.sleep(0.1)
    seen, uniq = set(), []
    for r in out:
        if r["name"] not in seen:
            seen.add(r["name"])
            uniq.append(r)
    return uniq


# --------------------------------------------------------------------------- the archive
def index_entries():
    t = (REPO / "index.html").read_text()
    out = []
    for m in re.finditer(r'issue-num">(\d+)<.*?issue-date">([^<]+)<.*?href="published/([^"]+)"[^>]*>(.*?)</a>', t, re.S):
        hed = re.sub(r"<svg.*?</svg>", "", m.group(4), flags=re.S)
        hed = re.sub(r"<[^>]+>", "", hed).strip()
        try:
            d = dt.datetime.strptime(m.group(2).strip(), "%B %d, %Y").date()
        except ValueError:
            continue
        out.append({"num": int(m.group(1)), "date": d, "file": m.group(3), "hed": hed})
    return out


def missed_sundays(sunday, entries):
    suns = sorted(e["date"] for e in entries if e["file"].startswith("sunday-"))
    if not suns:
        return []
    last = suns[-1]
    return [last + dt.timedelta(days=7 * k) for k in range(1, 60) if last + dt.timedelta(days=7 * k) < sunday]


# --------------------------------------------------------------------------- the page
def build(sunday, publish_num, sunday_no, exclude=()):
    odds = nfl_odds()
    games = week_games(sunday)
    if not games:
        raise SystemExit("no completed games this week; nothing to report")
    big = [g for g in pick_big(games, odds) if g["id"] not in exclude]
    ups = upset_rows(games)
    graded, pending = grade_ledger(sunday, write=False)
    card = today_card(sunday, odds)
    ahead = week_ahead(sunday)
    entries = index_entries()
    week_issues = [e for e in entries if sunday - dt.timedelta(days=7) <= e["date"] < sunday
                   and not e["file"].startswith("sunday-")]
    week_issues.sort(key=lambda e: e["num"])
    missed = missed_sundays(sunday, entries)

    allrow = ups[-1] if ups else None
    biggest = min((g for g in big if p_winner(g) is not None), key=p_winner, default=None)
    own = [r for r in graded if r.get("forecaster") == "The Sports Page"]
    others = [r for r in graded if r.get("forecaster") != "The Sports Page"]
    n_hit = sum(1 for r in graded if r.get("hit"))
    n_miss = len(graded) - n_hit

    # headline: the week's best story, never an inventory
    if biggest is not None and p_winner(biggest) < 0.4:
        w = cap(biggest[winner_side(biggest) + "_n"])
        w = " ".join(x if x == "the" and i else x[:1].upper() + x[1:] for i, x in enumerate(w.split()))
        pro = "They Win" if biggest["lg"] == "nfl" else "It Wins"
        hed = f"{esc(w)} Won a Game {pro} {count_in_100(p_winner(biggest))} Times in 100."
        hed_plain = html.unescape(hed)
        hed_html = f"{esc(w)} Won a Game <em>{pro} {count_in_100(p_winner(biggest))} Times in 100.</em>"
    else:
        fav_won = sum(1 for g in big if p_winner(g) is not None and p_winner(g) >= 0.5)
        hed = f"The Favorites Won {fav_won} of {len(big)} Big Games."
        hed_plain = hed
        hed_html = f"The Favorites Won <em>{fav_won} of {len(big)} Big Games.</em>"

    if allrow:
        verdict = ("an ordinary week" if allrow["lo"] <= allrow["act"] <= allrow["hi"]
                   else "a quiet week" if allrow["act"] < allrow["lo"] else "a wild week")
        arith = (f"Across {allrow['n']} games with a line, the lines expected about {allrow['exp']:.0f} upsets. "
                 f"There were {allrow['act']}: {verdict}.")
    else:
        verdict, arith = "a short week", ""
    deck = f"{len(big)} big games, the stat that jumped out of each, and how our forecasts did. {arith}"

    p = []
    a = p.append
    a(f'  <h1 class="hed">{hed_html}</h1>\n')
    a(f'  <div class="deck">{deck}</div>\n')
    a(f'  <div class="byline">By The Sports Page &middot; {sunday:%B %-d, %Y} &middot; Sunday Edition No. {sunday_no:03d}</div>\n')
    a('  <div class="stat-row">\n'
      f'    <div class="sc"><div class="v now">{publish_num}</div><div class="l">Issues Published</div></div>\n'
      + (f'    <div class="sc"><div class="v good">{n_hit} of {len(graded)}</div><div class="l">Forecasts Hit This Week</div></div>\n'
         if graded else f'    <div class="sc"><div class="v good">{len(pending)}</div><div class="l">Forecasts Still Open</div></div>\n') +
      f'    <div class="sc"><div class="v" style="color:var(--gold)">{500 - publish_num}</div><div class="l">Issues Remaining to 500</div></div>\n'
      '  </div>\n')
    # the reader's contract, in the first 130 words
    a("  <p><strong>The question:</strong> what did this week&rsquo;s big games show, and were we right?</p>\n")
    if allrow:
        a(f"  <p><strong>The answer:</strong> {arith}</p>\n")
    a("  <p><strong>Why it&rsquo;s surprising:</strong> you&rsquo;d expect the week&rsquo;s loudest result to be the strangest. "
      "Usually it&rsquo;s the one the line already saw coming, about as often as it said.</p>\n")
    a("  <p><strong>What you get:</strong> each big game in two lines, the number behind it, our scorecard, and today&rsquo;s closest games.</p>\n")
    a(f"  <p><strong>The scoreboard.</strong> {len(week_issues)} issues this week. {len(graded)} logged forecasts came due: "
      f"{n_hit} hit, {n_miss} missed, {len(pending)} still pending.</p>\n")
    if missed:
        days = ", ".join(f"{d:%B %-d}" for d in missed)
        a(f"  <p><strong>We owe you an apology.</strong> There was no Sunday Edition on {days}. We&rsquo;re sorry. "
          "This one was built and checked by machine, so a busy week can&rsquo;t cost you another.</p>\n")

    a('  <h2 class="sh">The Week&rsquo;s Big Games</h2>\n')
    a("  <p>Picked by what was at stake and how surprising the result was, not by fame. Read the line, then the stat.</p>\n")
    for g in big:
        a(f'  <h3 style="font-family:\'Playfair Display\',serif;font-size:1.05rem;margin:1.2rem 0 .3rem">{game_title(g)}</h3>\n')
        a(f"  <p>{game_note(g)}</p>\n")

    a('  <hr>\n  <h2 class="sh">Where We Were Right, Where We Were Wrong</h2>\n')
    if graded:
        a('  <table class="rec">\n    <thead><tr><th>Who</th><th>Forecast</th><th>What happened</th><th>Grade</th></tr></thead>\n    <tbody>\n')
        for r in own + others:
            ch = r.get("chance")
            chs = f", {count_in_100(float(ch))} in 100" if ch not in (None, "", "None") and not r.get("rule") else ""
            a(f'      <tr><td>{esc(r.get("forecaster", ""))}</td><td>{esc(r.get("game", ""))}: {esc(r.get("call", ""))}{chs}</td>'
              f'<td>{esc(r.get("outcome", ""))}</td><td class="mono">{"HIT" if r.get("hit") else "MISS"}</td></tr>\n')
        a("    </tbody>\n  </table>\n")
        if own and not any(r.get("hit") for r in own):
            a("  <p>That is a miss on our own call, and it goes down as one. A forecast we don&rsquo;t grade is just a story.</p>\n")
    else:
        a("  <p>No logged forecast came due this week. Nothing hit, nothing missed, nothing to account for.</p>\n")
    if pending:
        soon = sorted(pending, key=lambda r: r.get("resolves", ""))[:4]
        a("  <p>Still open: " + "; ".join(f"{esc(r.get('game', ''))} ({esc(r.get('forecaster', ''))}, due {esc(r.get('resolves', ''))})"
                                         for r in soon) + ".</p>\n")

    a('  <h2 class="sh">How Surprised Should You Be?</h2>\n')
    if ups:
        a("  <p>Here&rsquo;s the move that settles most arguments about a crazy week. Take every game with a line. Add up each "
          "underdog&rsquo;s chance of winning. That sum is how many upsets a normal week brings.</p>\n")
        for r in ups:
            a(f"  <p><strong>{esc(r['name'])}:</strong> {r['n']} games, about {r['exp']:.0f} upsets expected, {r['act']} happened. "
              f"Anything from {r['lo']} to {r['hi']} would be normal.</p>\n")
        a(figure(ups))
        if biggest is not None and p_winner(biggest) < 0.4:
            w = biggest[winner_side(biggest) + "_n"]
            a(f"  <p>So was {esc(w)}&rsquo;{'' if w.endswith('s') else 's'} win a shock? In its own game, yes: about {count_in_100(p_winner(biggest))} in 100. "
              f"Across {allrow['n'] if allrow else 'all the'} games, somebody was always going to pull one off. The line just "
              "couldn&rsquo;t say who.</p>\n")
    a("  <hr>\n")

    a('  <h2 class="sh">What to Watch Today, and Why</h2>\n')
    if card:
        a("  <p>Ranked by how close each game is to a coin flip, because that is where one play moves the most. "
          "Stakes from our <a href=\"https://thesportspage.net/odds.html\">Odds Board</a>.</p>\n")
        a('  <table class="rec">\n    <thead><tr><th>Game</th><th>Kickoff (ET)</th><th>Favorite&rsquo;s chance in 100</th><th>What hangs on it</th></tr></thead>\n    <tbody>\n')
        for i, r in enumerate(card):
            cls = ' class="hl"' if i == 0 else ""
            a(f'      <tr{cls}><td>{r["name"]}</td><td class="mono">{r["time"]}</td><td class="mono">{r["fav"]} {count_in_100(r["pf"])}</td><td>{r["stakes"]}</td></tr>\n')
        a("    </tbody>\n  </table>\n")
        a(f"  <p>If you watch one, watch <strong>{card[0]['name']}</strong>: {card[0]['fav']} at about {count_in_100(card[0]['pf'])} in 100 "
          "is as close as today gets.</p>\n")
    else:
        a("  <p>No NFL games with a line today.</p>\n")
    if ahead:
        a("  <p><strong>Coming this week:</strong> " + "; ".join(
            f"{r['name']} ({r['when']}, {r['chance']})" for r in ahead) + ".</p>\n")

    if week_issues:
        a(f'  <h2 class="sh">This Week in the Paper: Issues #{week_issues[0]["num"]}&ndash;{week_issues[-1]["num"]}</h2>\n')
        a('  <ol class="issue-list">\n')
        for e in week_issues:
            a(f'    <li><span class="inum">#{e["num"]}</span><span class="idate">{e["date"]:%b %-d}</span> &mdash; '
              f'<a href="{esc(e["file"])}">{esc(html.unescape(e["hed"]))}</a></li>\n')
        a("  </ol>\n")
    a("  <hr>\n")

    road = []
    road.append('  <h2 class="sh">What to Take Home</h2>\n')
    take = (f"Before you call a week wild, add up the underdogs&rsquo; chances. This week the lines expected about "
            f"{allrow['exp']:.0f} upsets and got {allrow['act']}." if allrow else
            "Before you call a week wild, add up the underdogs&rsquo; chances.")
    road.append(f"  <p>{take} Then pick today&rsquo;s game nearest a coin flip and watch it. You&rsquo;ll see more there than in any blowout.</p>\n")
    road.append('  <div class="pull">\n    <p>&ldquo;A long shot is startling in its own game. Across a whole week, somebody was always going to pull one off.&rdquo;</p>\n'
                f'    <cite>&mdash; The Sports Page, Sunday Edition No. {sunday_no:03d}</cite>\n  </div>\n\n')
    return {"main": "".join(p), "road": "".join(road), "hed": hed_plain, "hed_html": hed_html, "deck": deck,
            "games": big}


def assemble(sunday, publish_num, sunday_no, parts, out_path):
    t = TEMPLATE.read_text()
    desc = html.unescape(re.sub(r"<[^>]+>", "", parts["deck"]))[:300].replace('"', "&quot;")
    t = ("<!-- PUBLISH-META\ntopic: CFB\ntags: Sunday Edition, CFB:cfb, NFL:nfl, Scorecard\n"
         "generated: scripts/sunday_auto.py\n-->\n") + t
    t = re.sub(r"<title>.*?</title>", f"<title>The Sports Page — Sunday Edition No. {sunday_no:03d} — {sunday:%B %-d, %Y}</title>", t, count=1)
    t = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*"', lambda m: m.group(1) + parts["hed"].replace('"', "&quot;") + '"', t)
    t = re.sub(r'(<meta (?:property="og:description"|name="twitter:description") content=")[^"]*"', lambda m: m.group(1) + desc + '"', t)
    t = t.replace("https://thesportspage.net/published/sunday-recap-template.html", f"https://thesportspage.net/published/sunday-{sunday_no:03d}.html")
    t = re.sub(r'<div class="kicker">.*?</div>', '<div class="kicker">The Sunday Edition &middot; The Week in Games &middot; College &amp; NFL</div>', t, count=1, flags=re.S)
    t = re.sub(r'(<div class="datebar">\s*<span>).*?(</span>\s*<span>).*?(</span>)',
               lambda m: f"{m.group(1)}Sunday Edition No. {sunday_no:03d} &middot; Issue No. {publish_num}{m.group(2)}{sunday:%B %-d, %Y}{m.group(3)}",
               t, count=1, flags=re.S)
    a = t.index('  <h1 class="hed">')
    b = t.index("<!-- SECTION 5.5")
    t = t[:a] + parts["main"] + "  " + t[b:]
    a = t.index("<!-- SECTION 6: THE ROAD AHEAD -->")
    b = t.index("<!-- STORY IDEAS INBOX")
    t = t[:a] + parts["road"] + "  " + t[b:]
    t = re.sub(r'(<div class="footer">\s*<span>).*?(</span>\s*<span>).*?(</span>)',
               lambda m: f"{m.group(1)}The Sports Page &middot; Sunday Edition No. {sunday_no:03d} &middot; Issue No. {publish_num}{m.group(2)}Built from ESPN&rsquo;s feeds, checked against a second{m.group(3)}",
               t, count=1, flags=re.S)
    pathlib.Path(out_path).write_text(t)


# --------------------------------------------------------------------------- publishing
def sh(cmd, check=True):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"step failed: {cmd}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r


def fail_issue(sunday, msg):
    if os.environ.get("GH_TOKEN"):
        body = msg.replace('"', "'")[:6000]
        sh(f'gh issue create --label publish-failure --title "Sunday Edition failed ({sunday})" --body "{body}"', check=False)
    raise SystemExit(msg)


def published_today(sunday):
    sh("git fetch -q origin main", check=False)
    r = sh(f'git log origin/main --since="{sunday} 00:00" --grep="Sunday Edition" --pretty=%H', check=False)
    if r.stdout.strip():
        return True
    m = re.search(r'class="issue-date">([^<]+)<', (REPO / "index.html").read_text())
    return bool(m and m.group(1).strip() == f"{sunday:%B %-d, %Y}")


def publish(sunday, preview=None):
    entries = index_entries()
    publish_num = max(e["num"] for e in entries) + 1
    sunday_no = len(list((REPO / "published").glob("sunday-[0-9]*.html"))) + 1
    fname = f"sunday-{sunday_no:03d}.html"
    qpath = REPO / "queue" / fname
    if preview:
        parts = build(sunday, publish_num, sunday_no)
        assemble(sunday, publish_num, sunday_no, parts, preview)
        print(f"preview written: {preview}\n  headline: {parts['hed']}")
        return
    if published_today(sunday):
        print("Today's Sunday Edition is already published. Nothing to do.")
        return
    hand = qpath.exists() and sh(f"python3 scripts/sunday_ready.py {qpath}", check=False).returncode == 0
    if hand:
        print(f"publishing the hand draft {qpath.name}")
        t = qpath.read_text()
        hm = re.search(r'<h1 class="hed">(.*?)</h1>', t, re.S)
        hed_html = re.sub(r'<span class="hed-glyph".*?</svg></span>', "", hm.group(1), flags=re.S).strip() if hm else f"Sunday Edition No. {sunday_no:03d}"
        dm = re.search(r'<div class="deck">(.*?)</div>', t, re.S)
        deck = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", dm.group(1))).strip() if dm else ""
    else:
        try:
            parts = build(sunday, publish_num, sunday_no)
        except Exception as e:  # noqa: BLE001
            fail_issue(sunday, f"sunday_auto.py could not build the edition: {e}")
        assemble(sunday, publish_num, sunday_no, parts, qpath)
        hed_html, deck = parts["hed_html"], html.unescape(re.sub(r"<[^>]+>", "", parts["deck"]))
        # the score check: a failing game is dropped rather than printed wrong
        dropped = set()
        for _ in range(3):
            r = sh(f"python3 scripts/check_scores.py --quiet {qpath} --date {sunday - dt.timedelta(days=1)}", check=False)
            if r.returncode == 0:
                break
            bad = set(re.findall(r"\b(\d{1,3})[-\u2013](\d{1,3})\b", r.stdout))
            hit = {g["id"] for g in parts["games"] if any({str(g['hs']), str(g['as'])} == {x, y} for x, y in bad)}
            if not hit:
                fail_issue(sunday, f"score check failed and the bad score was not traced to a game:\n{r.stdout[-3000:]}")
            dropped |= hit
            print(f"score check flagged {len(hit)} game(s); dropping them and rebuilding")
            parts = build(sunday, publish_num, sunday_no, exclude=dropped)
            assemble(sunday, publish_num, sunday_no, parts, qpath)
        else:
            fail_issue(sunday, f"score check kept failing:\n{r.stdout[-3000:]}")
        grade_ledger(sunday, write=True)
        sh(f"python3 scripts/fetch_readership.py --inject {qpath}", check=False)
        sh(f"python3 scripts/add_emblem.py {qpath}")
        sh(f"python3 scripts/add_topic_glyph.py --topic CFB {qpath}")
        from inject_share import inject_into
        inject_into(str(qpath))
        t = qpath.read_text()
        desc = deck[:300].replace('"', "&quot;")
        t = t.replace('content="A daily statistics newsletter — one strange number, explained."', f'content="{desc}"')
        t = t.replace('content="https://thesportspage.net/assets/banner.png"', f'content="https://thesportspage.net/assets/og/sunday-{sunday_no:03d}.png"')
        qpath.write_text(t)
        r = sh(f"python3 scripts/sunday_ready.py {qpath}", check=False)
        if r.returncode != 0:
            fail_issue(sunday, f"sunday_ready.py refused the generated edition:\n{r.stdout}{r.stderr}")
    for chk in ("check_readability.py", "check_voice.py", "check_headline.py"):
        print(sh(f"python3 scripts/{chk} {qpath}", check=False).stdout[-600:])
    # move, index, card, feed, commit, push
    sh("git add -f " + str(qpath))
    sh(f"git mv -f {qpath} published/{fname}")
    import autopublish as AP
    glyph = re.search(r'<span class="hed-glyph".*?</svg></span>', (REPO / "published" / fname).read_text(), re.S)
    AP.insert_index_entry(publish_num, dt.datetime.combine(sunday, dt.time()), fname,
                          (glyph.group(0) if glyph else "") + hed_html, esc(deck),
                          [("Sunday Edition", ""), ("CFB", "cfb"), ("NFL", "nfl"), ("Scorecard", "")], "Sunday Edition")
    AP.update_claude_md(publish_num, fname, html.unescape(re.sub(r"<[^>]+>", "", hed_html)), dt.datetime.combine(sunday, dt.time()))
    sh(f"python3 scripts/generate_og_images.py {fname}", check=False)
    sh("python3 scripts/generate_rss.py")
    r = sh("python3 scripts/check_feed.py", check=False)
    if r.returncode != 0:
        sh("git checkout feed.xml", check=False)
        print("::warning::feed check failed; feed left as it was")
    sh(f"git add index.html CLAUDE.md feed.xml published/{fname} data/watercooler/predictions.jsonl")
    sh(f"git add assets/og/sunday-{sunday_no:03d}.png", check=False)
    plain = html.unescape(re.sub(r"<[^>]+>", "", hed_html))
    sh(f'git commit -q -m "Publish Issue #{publish_num}: Sunday Edition No. {sunday_no:03d} — {plain.replace(chr(34), "")}"')
    AP.safe_push(sunday)
    print(f"published Issue #{publish_num}: Sunday Edition No. {sunday_no:03d}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", help="the Sunday, YYYY-MM-DD (default today, Eastern)")
    ap.add_argument("--preview", help="build only, write the page here")
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()
    sunday = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
    if sunday.weekday() != 6 and not args.preview:
        raise SystemExit(f"{sunday} is not a Sunday; refusing to publish a Sunday Edition")
    if args.preview:
        publish(sunday, preview=args.preview)
    elif args.publish:
        publish(sunday)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
