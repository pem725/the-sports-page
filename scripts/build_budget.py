#!/usr/bin/env python3
"""Generate the editorial board's budget sheet from live files.

    python3 scripts/build_budget.py
    python3 scripts/build_budget.py --print     # stdout, write nothing

THE EDITOR, 2026-10-01: "The editors are going to be online at different times
during the day and different weeks. So let's do something more flexible and
permanent."

That rules out anything a human has to remember to refresh. This runs in the
daily workflow beside refresh_about and refresh_odds, so the board's page is
rebuilt every publishing day from QUEUE_ORDER.txt and the queue files
themselves. NOTHING on it is typed by hand -- if the running order changes, the
page changes, and if nobody changes the order the page still re-renders with the
dates walked forward.

WHY A GENERATOR AND NOT A WRITTEN PAGE. newsroom.html was hand-written and had
not been touched since 2026-08-30 while the archive moved from 155 to 186. A
page that documents a moving thing has to be generated or it lies, and it lies
quietly, which is the expensive kind. Same lesson as about.html.

ON PRIVACY, SAID PLAINLY BECAUSE IT WILL BE ASSUMED OTHERWISE. GitHub Pages
serves static files and cannot authenticate anybody. This page is UNLISTED, not
private: it sits at an unguessable path, carries noindex, and is excluded in
robots.txt, so it will not be crawled or stumbled upon. Anyone holding the link
can open it. For a four-person family board that is the right trade; if it ever
needs to be genuinely private, that requires an auth layer in front of the
domain, not a cleverer filename.
"""
import argparse
import datetime
import html as H
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
ORDER = REPO / "QUEUE_ORDER.txt"
# Unguessable path. Changing it invalidates every link already shared, so do not
# rotate it casually -- the whole point is that it gets sent round once.
SLUG = "board/k7q2-desk-9f4m"   # the old unlisted address; now only redirects
HOME = "board"                    # thesportspage.net/board/ -- the easy one (2026-10-15)

DECAY_NOTE = {
    "hot": "numbers move daily &middot; publish within ~3 days or rewrite",
    "dated": "tied to a fixed event &middot; must run before it",
    "slow": "season-bound &middot; stable for about three weeks",
    "keeps": "methods or history &middot; runs any time",
}


def meta(path):
    t = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"<!-- PUBLISH-META(.*?)-->", t, re.S)
    d = {k: v.split("#")[0].strip()
         for k, v in re.findall(r"^\s*(\w+):\s*(.+)$", m.group(1), re.M)} if m else {}
    body = re.sub(r"<!--.*?-->", "", t, flags=re.S)

    def text(pat):
        x = re.search(pat, body, re.S)
        return H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x.group(1)))).strip() if x else ""

    # Deck extraction walks tag depth. A non-greedy match to the first closing
    # tag stops at a nested <span> and silently truncates -- it took two decks
    # down to a dozen characters before anyone noticed.
    deck = ""
    o = re.search(r'<(\w+)[^>]*class="deck"[^>]*>', body)
    if o:
        tag, pos, depth = o.group(1), o.end(), 1
        for mm in re.finditer(rf"</?{tag}\b[^>]*>", body[pos:]):
            depth += -1 if mm.group(0).startswith("</") else 1
            if depth == 0:
                deck = H.unescape(re.sub(r"\s+", " ", re.sub(
                    r"<[^>]+>", "", body[pos:pos + mm.start()]))).strip()
                break
    return dict(file=path.name, topic=d.get("topic", "?"), decay=d.get("decay", "?"),
                tags=[s.strip().split(":")[0] for s in d.get("tags", "").split(",") if s.strip()],
                hed=text(r'<h[12][^>]*class="hed"[^>]*>(.*?)</h[12]>') or path.stem,
                deck=deck)


def schedule(rows, start=None):
    """Walk the real calendar: Mon-Sat publish, Sunday is the Sunday Edition."""
    d = start or datetime.date.today()
    out = []
    for r in rows:
        while d.weekday() == 6:
            out.append(("sunday", d, None))
            d += datetime.timedelta(days=1)
        out.append(("slot", d, r))
        d += datetime.timedelta(days=1)
    return out


def esc(s):
    return H.escape(s, quote=False)


def count_strip(s):
    """The readership numbers at the top of the board. Empty if no source answered."""
    if not s or not any(k in s for k in ("subscribers", "views_7d", "cf_visits_7d")):
        return ""
    cells = []
    if "subscribers" in s:
        new = s.get("new_7d", 0)
        cells.append(f'<div><span>Subscribers</span><b>{s["subscribers"]:,}</b>'
                     f'<small>{"+" if new else ""}{new} this week</small></div>')
    if "opens_avg" in s:
        cells.append(f'<div><span>Open each issue</span><b>about {round(s["opens_avg"]):,}</b>'
                     f'<small>average of the last 7 emails</small></div>')
    if "views_7d" in s:
        cells.append(f'<div><span>Site visits</span><b>{s["views_7d"]:,}</b>'
                     f'<small>last 7 days; {s.get("views_prev_7d", 0):,} the week before</small></div>')
    if "cf_visits_7d" in s:
        # Cloudflare's second count, beside GoatCounter's. They never agree exactly.
        cells.append(f'<div><span>Visits, Cloudflare\'s count</span><b>{s["cf_visits_7d"]:,}</b>'
                     f'<small>{s["cf_views_7d"]:,} pages read; {s.get("cf_prev_visits_7d", 0):,} visits '
                     f'the week before. A second counter, so it will differ from the one beside it.</small></div>')
    if "top" in s:
        t = s["top"]
        cells.append(f'<div class="top"><span>Most read this week</span>'
                     f'<b><a href="https://thesportspage.net{esc(t["path"])}" '
                     f'style="color:inherit">{esc(t["hed"])}</a></b>'
                     f'<small>{t["views"]:,} visits</small></div>')
    pace = ""
    if "pace_needed" in s:
        pace = (f'\n  <p class="pace">The goal is <strong>2,000 readers by Issue #500</strong>, about '
                f'{round(s["weeks_left"])} weeks away. That takes about '
                f'<strong>{max(round(s["pace_needed"]), 0):,} new readers a week</strong>.</p>')
    return ('  <section class="count" aria-label="Readership">\n    ' + "\n    ".join(cells)
            + '\n  </section>' + pace + '\n')


BRIEF = REPO / "data" / "board-brief.json"


def brief_box(slots, built):
    """The top of the board: what we need, what's pressing, what isn't, what's new.

    The editor, 2026-10-18: "They're not going to read 100 pages... right up top,
    what do you need? What's pressing? What's not pressing?" Hand-written lines
    live in data/board-brief.json; the queue's runway is computed here, because a
    line a human must remember to update is the line that goes stale first.
    """
    try:
        b = json.loads(BRIEF.read_text(encoding="utf-8"))
    except Exception:
        b = {}
    ask, pressing = list(b.get("ask", [])), list(b.get("pressing", []))
    keeps = sum(1 for _, _, r in slots if r["decay"] == "keeps")
    if not slots:
        pressing.insert(0, "<strong>Nothing is scheduled.</strong> The queue is empty &mdash; "
                           "we need a story for the next publishing day.")
        ask.insert(0, "<strong>Send a story idea today.</strong> The queue is empty.")
    else:
        last = slots[-1][1]
        if len(slots) <= 3:
            pressing.insert(0, f"<strong>The queue runs out after {last:%a %-d %b}.</strong> "
                               f"{len(slots)} piece{'s' if len(slots) != 1 else ''} left.")
        if keeps < 2:
            pressing.append("No evergreen pieces in reserve, so breaking news has nowhere to go.")
    when = ""
    try:
        age = (built - datetime.date.fromisoformat(b.get("updated", ""))).days
        when = f"Updated {datetime.date.fromisoformat(b['updated']):%-d %b}"
        if age > 10:
            when += " &middot; may be stale"
    except Exception:
        pass

    def ul(items):
        return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>" if items else "<p>Nothing.</p>"
    cells = [("What we need from you", "need", ask), ("Pressing", "press", pressing),
             ("Not pressing", "later", b.get("later", [])), ("What's new", "news", b.get("news", []))]
    body = "\n    ".join(f'<div class="b-{k}"><h2>{t}</h2>{ul(v)}</div>' for t, k, v in cells)
    return (f'  <section class="brief" aria-label="This week">\n    {body}\n  </section>\n'
            f'  <p class="b-when">{when}</p>\n')


def render(items, published, built, count=""):
    slots = [x for x in items if x[0] == "slot"]
    last = slots[-1][1] if slots else built
    hot = sum(1 for _, _, r in slots if r["decay"] == "hot")
    keeps = sum(1 for _, _, r in slots if r["decay"] == "keeps")
    rows = []
    for kind, d, r in items:
        if kind == "sunday":
            rows.append(
                '    <div class="sunday">\n'
                f'      <div class="when">Sun {d.day}</div>\n'
                '      <p>Sunday Edition &mdash; the weekly scorecard runs instead. '
                'No regular issue, ever.</p>\n'
                '    </div>')
            continue
        chips = (f'<span class="chip topic">{esc(r["topic"])}</span>'
                 f'<span class="chip d-{esc(r["decay"])}">{esc(r["decay"])}</span>')
        rows.append(
            f'    <div class="slot{" is-hot" if r["decay"]=="hot" else ""}">\n'
            f'      <div class="when"><b>{d.strftime("%a")} {d.day}</b>{d.strftime("%b")}</div>\n'
            '      <div>\n'
            f'        <p class="hed disp"><a href="https://thesportspage.net/queue/{esc(r["file"])}">'
            f'{esc(r["hed"])}</a></p>\n'
            f'        <div class="chips">{chips}</div>\n'
            '      </div>\n'
            '    </div>')
    legend = "".join(
        f'<div><span class="chip d-{k}">{k}</span> {v}</div>' for k, v in DECAY_NOTE.items())
    return TEMPLATE.format(
        rows="\n".join(rows) or '    <p class="empty">Nothing scheduled yet. Send an idea.</p>',
        legend=legend, published=published, count=count, brief=brief_box(slots, built),
        nslots=len(slots), hot=hot, keeps=keeps,
        through=last.strftime("%a %-d %b %Y"),
        built=built.strftime("%-d %b %Y"))


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<script>try{{var t=localStorage.getItem('tsp-board-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow, noarchive">
<title>The Sports Page &mdash; The Budget</title>
<style>
:root{{
  --ink:#1a1208; --paper:#f5f0e8; --ground:#e0d8c5; --rule:#c8b99a;
  --rust:#b83a1e; --steel:#2c4a6e; --gold:#9a7320; --muted:#6b5e4a;
  --card:#ede5d2; --shadow:0 6px 40px rgba(26,18,8,.18);
}}
@media (prefers-color-scheme:dark){{
  :root{{--ink:#ece2cf;--paper:#1d1810;--ground:#120e08;--rule:#453a28;
  --rust:#e07050;--steel:#7fa8d4;--gold:#d6a949;--muted:#9c8d75;
  --card:#262013;--shadow:0 6px 40px rgba(0,0,0,.5);}}
}}
:root[data-theme="dark"]{{--ink:#ece2cf;--paper:#1d1810;--ground:#120e08;--rule:#453a28;
  --rust:#e07050;--steel:#7fa8d4;--gold:#d6a949;--muted:#9c8d75;
  --card:#262013;--shadow:0 6px 40px rgba(0,0,0,.5);}}
:root[data-theme="light"]{{--ink:#1a1208;--paper:#f5f0e8;--ground:#e0d8c5;--rule:#c8b99a;
  --rust:#b83a1e;--steel:#2c4a6e;--gold:#9a7320;--muted:#6b5e4a;
  --card:#ede5d2;--shadow:0 6px 40px rgba(26,18,8,.18);}}
*,*::before,*::after{{box-sizing:border-box}}
body{{margin:0;padding:1.5rem 1rem 4rem;background:var(--ground);color:var(--ink);
  font-family:Georgia,'Times New Roman',serif;font-size:17px;line-height:1.68;
  -webkit-text-size-adjust:100%}}
.disp{{font-family:'Iowan Old Style','Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif}}
.wrap{{max-width:920px;margin:0 auto}}
.mast{{text-align:center;border-top:4px solid var(--ink);padding-top:.5rem}}
.eyebrow{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.64rem;
  letter-spacing:.22em;text-transform:uppercase;color:var(--muted)}}
.mast h1{{font-family:'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif;
  font-size:clamp(2rem,6vw,3.1rem);font-weight:700;letter-spacing:.04em;
  text-transform:uppercase;line-height:1.08;margin:.15rem 0 .1rem;text-wrap:balance}}
.mast .tag{{font-style:italic;color:var(--muted);font-size:.95rem;margin:0}}
.brief{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:.5rem;margin:1rem 0 0}}
.brief > div{{background:var(--paper);border-top:3px solid var(--ink);padding:.6rem .85rem .5rem}}
.brief h2{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.66rem;letter-spacing:.14em;
  text-transform:uppercase;margin:0 0 .3rem;color:var(--muted);font-weight:600}}
.brief .b-need{{border-top-color:var(--rust)}}
.brief .b-need h2,.brief .b-press h2{{color:var(--rust)}}
.brief ul{{margin:0;padding-left:1.1rem}}
.brief li{{font-size:.95rem;line-height:1.45;margin:0 0 .35rem}}
.brief p{{margin:0;font-size:.9rem;color:var(--muted)}}
.b-when{{margin:.3rem 0 0;font-size:.72rem;color:var(--muted);text-align:right;
  font-family:ui-monospace,Menlo,Consolas,monospace}}
.sh2{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.66rem;letter-spacing:.14em;
  text-transform:uppercase;color:var(--muted);margin:1.2rem 0 0;font-weight:600}}
.empty{{font-style:italic;color:var(--muted)}}
.more{{margin:1.6rem 0 0;border-top:1px solid var(--rule);padding-top:.8rem}}
.more summary{{cursor:pointer;font-weight:700;font-size:.95rem}}
.count{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.5rem;margin:.9rem 0 0}}
.count div{{background:var(--paper);border-top:3px solid var(--ink);padding:.5rem .75rem .55rem}}
.count b{{display:block;font-family:'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif;
  font-size:1.6rem;line-height:1.1;font-variant-numeric:tabular-nums}}
.count span{{display:block;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.6rem;
  letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}}
.count small{{display:block;font-size:.8rem;color:var(--muted);line-height:1.35;margin-top:.15rem}}
.campaigns{{margin:1.2rem 0 0;background:var(--paper);border-top:3px solid var(--ink);padding:.6rem .8rem .8rem}}
.campaigns h2{{font-size:1rem;margin:0 0 .3rem}}
.campaigns p{{font-size:.82rem;color:var(--muted);margin:.2rem 0 .5rem}}
.camp{{width:100%;border-collapse:collapse;font-size:.8rem;margin-top:.5rem}}
.camp th,.camp td{{text-align:left;padding:.25rem .4rem;border-bottom:1px solid #d8cfbb}}
.count .top b{{font-size:1rem;line-height:1.3}}
.pace{{font-size:.92rem;margin:.55rem 0 0;color:var(--ink)}}
.pace strong{{color:var(--rust)}}
.desk{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.5rem;margin:1rem 0 0}}
.desk a{{display:block;background:var(--card);border-left:3px solid var(--steel);padding:.55rem .75rem;
  color:var(--ink);text-decoration:none;font-weight:700;font-size:.95rem;line-height:1.3}}
.desk a:hover{{border-left-color:var(--rust)}}
.desk small{{display:block;font-weight:400;font-size:.78rem;color:var(--muted)}}
.rulebar{{display:flex;justify-content:space-between;gap:.5rem;flex-wrap:wrap;
  font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.63rem;letter-spacing:.1em;
  color:var(--muted);border-top:1px solid var(--ink);border-bottom:3px double var(--ink);
  padding:.35rem 0;margin-top:.45rem;font-variant-numeric:tabular-nums}}
.sheet{{background:var(--paper);border:1px solid var(--rule);box-shadow:var(--shadow);
  padding:2.2rem 2.4rem 2.6rem;margin-top:.9rem}}
@media(max-width:620px){{.sheet{{padding:1.4rem 1.2rem 1.8rem}}}}
.lede{{font-size:1.06rem;margin:0 0 1.6rem;max-width:62ch}}
.lede strong{{color:var(--rust)}}
h2.sh{{font-family:'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif;
  font-size:1.12rem;font-weight:700;text-transform:uppercase;letter-spacing:.055em;
  border-bottom:2px solid var(--rust);padding-bottom:.22rem;margin:2.4rem 0 .3rem;
  text-wrap:balance}}
h2.sh:first-of-type{{margin-top:.4rem}}
.shnote{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.63rem;
  letter-spacing:.09em;color:var(--muted);text-transform:uppercase;margin:0 0 1.1rem}}
.slot{{display:grid;grid-template-columns:5.4rem 1fr;gap:0 1.25rem;
  border-top:1px solid var(--rule);padding:.95rem 0}}
.slot:first-of-type{{border-top:none}}
.slot.is-hot{{border-left:3px solid var(--rust);padding-left:.8rem;margin-left:-.8rem}}
.when{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.7rem;
  letter-spacing:.04em;color:var(--muted);font-variant-numeric:tabular-nums;
  padding-top:.3rem;line-height:1.5}}
.when b{{display:block;color:var(--ink);font-weight:600;font-size:.76rem}}
.hed{{font-family:'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif;
  font-size:1.2rem;font-weight:700;line-height:1.28;margin:0 0 .3rem;text-wrap:balance}}
.hed a{{color:inherit;border-bottom:1px solid var(--rule)}}
.hed a:hover{{color:var(--rust);border-bottom-color:var(--rust)}}
.deck{{font-size:.93rem;color:var(--muted);margin:0 0 .5rem;max-width:64ch;line-height:1.6}}
.chips{{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center}}
.chip{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.59rem;
  letter-spacing:.11em;text-transform:uppercase;padding:.18rem .44rem;
  border:1px solid var(--rule);color:var(--muted);border-radius:2px}}
.chip.topic{{border-color:var(--steel);color:var(--steel);font-weight:600}}
.chip.d-hot{{border-color:var(--rust);color:var(--rust);font-weight:600}}
.chip.d-dated{{border-color:var(--gold);color:var(--gold);font-weight:600}}
.chip.d-slow{{border-color:var(--steel);color:var(--steel)}}
.chip.d-keeps{{border-color:var(--rule);color:var(--muted)}}
.sunday{{display:grid;grid-template-columns:5.4rem 1fr;gap:0 1.25rem;
  border-top:1px solid var(--rule);padding:.5rem 0;align-items:center}}
.sunday .when{{padding-top:0}}
.sunday p{{margin:0;font-size:.82rem;font-style:italic;color:var(--muted)}}
.legend{{display:grid;grid-template-columns:repeat(auto-fit,minmax(248px,1fr));gap:.45rem 1.1rem;
  margin:1rem 0 0;font-size:.82rem;color:var(--muted)}}
.legend .chip{{margin-right:.35rem}}
.test{{margin:0;padding:0;list-style:none;counter-reset:t}}
.test li{{counter-increment:t;position:relative;padding:.55rem 0 .55rem 2.3rem;
  border-top:1px solid var(--rule);font-size:.97rem}}
.test li:first-child{{border-top:none}}
.test li::before{{content:counter(t);position:absolute;left:0;top:.62rem;
  font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.72rem;font-weight:600;color:var(--rust)}}
.test em{{color:var(--muted)}}
.formula{{background:var(--card);border:1px solid var(--rule);padding:1rem 1.1rem;
  margin:1.1rem 0;overflow-x:auto}}
.formula code{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.78rem;
  color:var(--ink);white-space:pre;display:block;line-height:1.75}}
.formula .k{{color:var(--rust);font-weight:600}}
.send{{display:grid;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));gap:1px;
  background:var(--rule);border:1px solid var(--rule);margin:1.1rem 0 0}}
.send > div{{background:var(--paper);padding:1rem 1.1rem}}
.send h3{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.63rem;
  letter-spacing:.13em;text-transform:uppercase;color:var(--muted);margin:0 0 .4rem;font-weight:600}}
.send p{{margin:0;font-size:.92rem;line-height:1.6}}
a{{color:var(--rust);text-decoration:none;border-bottom:1px solid rgba(184,58,30,.38)}}
a:hover{{border-bottom-color:var(--rust)}}
a:focus-visible{{outline:2px solid var(--steel);outline-offset:3px;border-radius:1px}}
.board{{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.9rem}}
.board span{{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.68rem;
  letter-spacing:.09em;border:1px solid var(--rule);padding:.26rem .6rem;color:var(--muted)}}
.foot{{border-top:3px double var(--ink);margin-top:2.4rem;padding-top:.7rem;
  display:flex;justify-content:space-between;flex-wrap:wrap;gap:.4rem;
  font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.6rem;
  letter-spacing:.07em;color:var(--muted)}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
</style>
</head>
<body>
<div class="wrap">

  <header class="mast">
    <div class="eyebrow">For the Editorial Board &middot; Locked</div>
    <h1 class="disp">The Board</h1>
    <div class="rulebar">
      <span>{published} issues published</span>
      <span>{nslots} scheduled</span>
      <span>Rebuilt {built}</span>
    </div>
  </header>

{brief}
  <h2 class="sh2">The goal</h2>
{count}
  <nav class="desk" aria-label="Board pages">
    <a href="https://thesportspage.net/newsroom.html">The Newsroom<small>ranked ideas &amp; held stories</small></a>
    <a href="https://github.com/pem725/the-sports-page/blob/main/tracking/open-calls.md" target="_blank" rel="noopener">Open Calls<small>predictions awaiting a grade</small></a>
    <a href="https://github.com/pem725/the-sports-page/blob/main/tracking/back-burner.md" target="_blank" rel="noopener">Back Burner<small>benched pieces &amp; why</small></a>
    <a href="https://github.com/pem725/the-sports-page/blob/main/tracking/reader-questions.md" target="_blank" rel="noopener">Reader Questions<small>what people asked</small></a>
    <a href="https://github.com/pem725/the-sports-page/blob/main/tracking/picks-ledger.md" target="_blank" rel="noopener">Picks Ledger<small>every pool pick, graded</small></a>
  </nav>

  <div class="sheet">

    <h2 class="sh">Coming Up</h2>
    <p class="shnote">One issue a day, Mon&ndash;Sat. A new idea takes one of these slots.</p>

{rows}

    <details class="more">
      <summary>How we pick stories, and how to send one</summary>
    <div class="legend">{legend}</div>

    <h2 class="sh">What Makes an Idea Run</h2>
    <p class="shnote">Three questions. It needs all three, not two.</p>

    <ol class="test">
      <li><strong>Is there a number in it, or could there be?</strong>
        <em>You do not need the number. You need to believe one exists.</em></li>
      <li><strong>Could it not be settled at the table?</strong>
        <em>If somebody can end the argument with their phone, it is a fact, not an issue.</em></li>
      <li><strong>Could a reasonable person be wrong about it?</strong>
        <em>This is the one that matters. If nobody holds the wrong belief, there is nothing to correct.</em></li>
    </ol>

    <p style="margin:1.4rem 0 0;font-size:.97rem">When several ideas clear the bar on the same day,
    this decides the order:</p>

    <div class="formula">
      <code><span class="k">NEWSINESS</span> = (GRIP / 10) &times; (0.35 TWIST + 0.25 CLOCK + 0.15 STACK + 0.25 CARRY)</code>
    </div>

    <p style="margin:0;font-size:.95rem;max-width:62ch"><strong>GRIP multiplies rather than adds,
    and that is the editorial position.</strong> This paper is statistics driven by sport, not sport
    driven by statistics. A Super Bowl with a dull number scores near nothing. A Tuesday game between
    two eliminated clubs with a shocking number can lead. Audience &mdash; STACK &mdash; carries the
    smallest weight on purpose.</p>

    <h2 class="sh">Send It</h2>
    <p class="shnote">Hand-written, in your own words. There is no form and none is wanted.</p>

    <div class="send">
      <div>
        <h3>By email</h3>
        <p><a href="mailto:ideas@thesportspage.net?subject=Idea%20for%20The%20Sports%20Page">ideas@thesportspage.net</a><br>
        Half an idea is fine. A question you lost an argument about is better.</p>
      </div>
      <div>
        <h3>What helps most</h3>
        <p>Where you saw it, and roughly when. If you are not sure where a number came from, write
        <em>unknown</em> and we will chase it.</p>
      </div>
      <div>
        <h3>One hard rule</h3>
        <p>An assistant may point you at a fact. It may never be the source of one. A missing number
        costs an hour; a wrong one costs us a headline.</p>
      </div>
    </div>

    <h2 class="sh">The Board</h2>
    <p class="shnote">Scores independently. Disagreement is where the rubric gets tuned.</p>
    <div class="board"><span>Sean</span><span>Tim</span><span>Patrick jr</span><span>Patrick</span></div>
    <p style="margin:1rem 0 0;font-size:.93rem;max-width:62ch;color:var(--muted)">A metric nobody can
    argue with is a metric nobody is using. If you think something on this page is the wrong call,
    that is the most useful thing you can send.</p>

    </details>

    <div class="foot">
      <span>The Sports Page</span>
      <span>Rebuilt {built}</span>
      <span>Locked &middot; the link is safe to share; the passphrase is not</span>
    </div>

  </div>
</div>
<button id="theme-toggle" type="button" aria-label="Switch between light and dark"
  style="position:fixed;top:.7rem;right:.7rem;z-index:50;font-family:'Roboto Mono',monospace;font-size:.72rem;
  letter-spacing:.06em;padding:.45rem .75rem;border:1px solid var(--rule);background:var(--paper);color:var(--ink);
  border-radius:999px;cursor:pointer;box-shadow:var(--shadow)"></button>
<script>
(function(){{
  var root=document.documentElement, b=document.getElementById('theme-toggle');
  function cur(){{ var t=root.getAttribute('data-theme'); if(t) return t;
    return window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; }}
  function label(){{ b.textContent = cur()==='dark' ? 'Light mode' : 'Dark mode'; }}
  b.addEventListener('click', function(){{ var n = cur()==='dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', n); try{{ localStorage.setItem('tsp-board-theme', n); }}catch(e){{}} label(); }});
  label();
}})();
</script>
</body>
</html>
"""


REDIRECT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta http-equiv="refresh" content="0; url=https://thesportspage.net/board/">
<title>The Board has moved</title></head>
<body><p>The board now lives at <a href="https://thesportspage.net/board/">thesportspage.net/board</a>.</p></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", dest="show", action="store_true")
    a = ap.parse_args()

    order = [l.strip() for l in ORDER.read_text().split("\n") if l.strip()]
    rows = []
    for name in order:
        p = REPO / "queue" / name
        if p.exists() and not name.startswith("_"):
            rows.append(meta(p))
    # An empty queue is news for the board, not a reason to stop building it --
    # brief_box() puts "nothing is scheduled" at the top in red.

    index = (REPO / "index.html").read_text(encoding="utf-8")
    published = index.count('class="issue-num"')
    today = datetime.date.today()
    # If today's issue is already out (the daily run builds this AFTER publishing),
    # the running order starts tomorrow. Before 2026-10-15 it started today
    # regardless, and listed tomorrow's piece in a slot that had already run.
    m = re.search(r'class="issue-date">([^<]+)<', index)
    start = today
    if m and m.group(1).strip() == f"{today:%B} {today.day}, {today.year}":
        start = today + datetime.timedelta(days=1)
    # The readership count. Fetched at build time and shown only inside the locked
    # page -- never written to the public repo. Any failure just drops the strip.
    sys.path.insert(0, str(REPO / "scripts"))
    try:
        import readership_stats
        count = count_strip(readership_stats.stats(published))
    except Exception as e:
        print(f"  budget: readership strip skipped ({type(e).__name__})")
        count = ""
    # The ABA campaign chart: phases from data/campaign-log.json, numbers fetched now
    # and shown only inside the locked page. A failure drops the chart, never the board.
    try:
        import campaigns
        count += campaigns.board_section(campaigns.series(today))
    except Exception as e:
        print(f"  budget: campaign chart skipped ({type(e).__name__})")
    page = render(schedule(rows, start), published, today, count)

    if a.show:
        print(page)
        return 0

    sys.path.insert(0, str(REPO / "scripts"))
    import lock_page
    home = REPO / HOME / "index.html"
    legacy = REPO / SLUG / "index.html"
    home.parent.mkdir(parents=True, exist_ok=True)
    legacy.parent.mkdir(parents=True, exist_ok=True)
    if lock_page.have_passphrase():
        # The board, encrypted, at the easy address. The old long link forwards
        # there, so nobody's bookmark breaks and no plaintext copy stays served.
        home.write_text(lock_page.lock(page, "The Board \u2014 The Sports Page"), encoding="utf-8")
        legacy.write_text(REDIRECT, encoding="utf-8")
        print(f"  budget: {len(rows)} slots, {published} published -> /{HOME}/ (locked)")
    else:
        # No passphrase on this machine/runner: never publish the board unlocked
        # at the easy address. Keep the old unlisted page working until it is set.
        home.write_text(lock_page.not_ready_page("The Board \u2014 The Sports Page"), encoding="utf-8")
        legacy.write_text(page, encoding="utf-8")
        print(f"  budget: BOARD_PASSPHRASE unset -- /{HOME}/ shows 'being locked'; "
              f"old unlisted page kept at /{SLUG}/")
    return 0
    out = REPO / SLUG / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"  budget: {len(rows)} slots, {published} published -> /{SLUG}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
