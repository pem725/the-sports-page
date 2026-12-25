#!/usr/bin/env python3
"""Build concepts/index.html, the reader's shelf of concept primers.

Editor, 2026-12-25: "Where's the primer section?" There wasn't one: 29 primers were
reachable only through the (i) links inside issues. This page is generated from
concepts/registry.json (titles, numbers, themes) and from the primers themselves (each
one's deck), and it counts the issues that link to each primer by scanning published/,
so it cannot drift from the files.

    python3 scripts/build_concepts_index.py          # write concepts/index.html
    python3 scripts/build_concepts_index.py --check  # exit 1 if the page is stale
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "concepts" / "registry.json"
OUT = ROOT / "concepts" / "index.html"

# Reader-facing names for the registry's themes, in shelf order.
THEMES = [
    ("inference-traps", "Traps in reasoning", "The mistakes that make a true number tell a false story."),
    ("uncertainty", "Uncertainty", "How sure to be, and how to say so."),
    ("measurement", "Measuring things", "What a number captures, and what it leaves out."),
    ("modeling", "Models", "Simple pictures of a messy world, and how far to trust them."),
    ("design", "Study design", "Who and what you count decides what you can learn."),
    ("judgment", "Judgment", "How people, fans and experts alike, actually decide."),
    ("decision", "Decisions", "Choosing well when you know what you want."),
    ("epistemics", "How we know", "What counts as evidence in the first place."),
]


def deck(path: Path) -> str:
    """First sentence of a primer's deck, as plain text."""
    s = path.read_text(encoding="utf-8")
    m = re.search(r'<div class="deck">(.*?)</div>', s, re.S)
    if not m:
        return ""
    t = re.sub(r"<[^>]+>", "", m.group(1))
    t = html.unescape(" ".join(t.split()))
    first = re.split(r"(?<=[.?!])\s", t, maxsplit=1)[0]
    return first


def archive() -> dict:
    """Published file name -> (reader issue number, headline), read from index.html."""
    s = (ROOT / "index.html").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'class="issue-num">([^<]+)</div>.*?class="issue-hed"><a href="published/([^"]+)">(.*?)</a>', s, re.S):
        num, fname, hed = m.groups()
        hed = re.sub(r'<span class="hed-glyph".*?</span>', "", hed, flags=re.S)
        hed = html.unescape(" ".join(re.sub(r"<[^>]+>", "", hed).split()))
        out.setdefault(fname, (num.strip(), hed))
    return out


def issue_uses() -> dict:
    """Primer id -> published issues that link to it, newest first, scanned from the files."""
    arch = archive()
    uses = {}
    for f in (ROOT / "published").glob("*.html"):
        if f.name not in arch:
            continue
        s = f.read_text(encoding="utf-8", errors="ignore")
        for cid in set(re.findall(r"concepts/([a-z0-9-]+)\.html", s)):
            uses.setdefault(cid, []).append((f.name,) + arch[f.name])
    def key(u):
        n = re.sub(r"\D", "", u[1])
        return int(n) if n else 0
    for v in uses.values():
        v.sort(key=key, reverse=True)
    return uses


def build() -> str:
    reg = json.loads(REG.read_text(encoding="utf-8"))
    uses = issue_uses()
    concepts = [c for c in reg["concepts"] if c.get("status") == "published" and c.get("primer")]
    known = {t for t, _, _ in THEMES}
    unknown = sorted({c["theme"] for c in concepts} - known)
    if unknown:
        sys.exit(f"build_concepts_index: themes with no shelf name: {unknown}")

    shelves = []
    for key, name, blurb in THEMES:
        items = sorted((c for c in concepts if c["theme"] == key), key=lambda c: c["no"])
        if not items:
            continue
        rows = []
        for c in items:
            href = Path(c["primer"]).name
            u = uses.get(c["id"], [])
            if u:
                links = "".join(
                    f'<li><a href="../published/{fn}"><span class="in">#{num}</span> {html.escape(hed)}</a></li>'
                    for fn, num, hed in u)
                label = f"See it at work in {len(u)} issue{'s' if len(u) != 1 else ''}"
                used = f'<details{" open" if len(u) <= 3 else ""}><summary>{label}</summary><ul class="ex">{links}</ul></details>'
            else:
                used = '<p class="used">No issue uses it yet. The first one is coming.</p>'
            rows.append(
                f'    <li><a href="{href}"><span class="no">No. {c["no"]:02d}</span>'
                f'<span class="t">{html.escape(c["title"])}</span></a>'
                f'<p>{html.escape(deck(ROOT / c["primer"]))}</p>'
                f'{used}</li>'
            )
        shelves.append(
            f'  <section class="shelf" id="{key}">\n'
            f'    <h2>{name}</h2>\n    <p class="blurb">{blurb}</p>\n'
            f'    <ul>\n' + "\n".join(rows) + "\n    </ul>\n  </section>"
        )

    n = len(concepts)
    toc = " ".join(f'<a href="#{k}">{nm}</a>' for k, nm, _ in THEMES
                   if any(c["theme"] == k for c in concepts))
    return TEMPLATE.format(n=n, toc=toc, shelves="\n".join(shelves))


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Sports Page &mdash; The Primers</title>
<meta name="description" content="Every idea The Sports Page teaches, one short primer each: base rates, regression to the mean, survivorship bias and more.">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;0,900;1,400;1,700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Roboto+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{--ink:#1a1208;--cream:#f5f0e8;--aged:#e0d8c5;--rust:#b83a1e;--steel:#2c4a6e;--gold:#c9962a;--muted:#6b5e4a;--div:#c8b99a;--card:#ede5d2}}
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--aged);color:var(--ink);font-family:'Libre Baskerville',Georgia,serif;font-size:16px;line-height:1.7;padding:1.5rem 1rem 3rem}}
.masthead{{max-width:860px;margin:0 auto;text-align:center;border-top:4px solid var(--ink);padding:.5rem 0 0}}
.kicker{{font-family:'Roboto Mono',monospace;font-size:.68rem;letter-spacing:.22em;text-transform:uppercase;color:var(--muted)}}
.title{{font-family:'Playfair Display',serif;font-size:clamp(1.6rem,4vw,2.6rem);font-weight:700;letter-spacing:.04em;text-transform:uppercase;margin:.1rem 0}}
.title a{{color:inherit;text-decoration:none}}
.paper{{max-width:860px;margin:.8rem auto 0;background:var(--cream);padding:2rem 2.2rem 2.4rem;box-shadow:0 6px 40px rgba(0,0,0,.2);border:1px solid var(--div)}}
@media(max-width:600px){{.paper{{padding:1.2rem 1rem}}}}
h1{{font-family:'Playfair Display',serif;font-size:clamp(1.7rem,4vw,2.4rem);font-weight:900;line-height:1.12;margin-bottom:.4rem}}
.deck{{font-style:italic;font-size:1rem;color:var(--muted);border-left:3px solid var(--rust);padding-left:.9rem;margin:.6rem 0 1.2rem;line-height:1.5}}
.toc{{font-family:'Roboto Mono',monospace;font-size:.68rem;line-height:2;margin-bottom:1rem}}
.toc a{{color:var(--steel);text-decoration:none;border-bottom:1px dotted var(--steel);margin-right:.7rem;white-space:nowrap}}
.shelf{{border-top:3px double var(--ink);padding-top:.8rem;margin-top:1.4rem;scroll-margin-top:4.5rem}}
.shelf h2{{font-family:'Playfair Display',serif;font-size:1.45rem;font-weight:900}}
.blurb{{color:var(--muted);font-size:.9rem;margin-bottom:.4rem}}
.shelf ul{{list-style:none}}
.shelf li{{border-top:1px solid var(--div);padding:.7rem 0 .6rem}}
.shelf li a{{text-decoration:none;color:var(--ink)}}
.shelf li a:hover .t{{color:var(--rust)}}
.no{{font-family:'Roboto Mono',monospace;font-size:.62rem;letter-spacing:.14em;color:var(--rust);margin-right:.6rem;vertical-align:.25em}}
.t{{font-family:'Playfair Display',serif;font-size:1.15rem;font-weight:700}}
.shelf li p{{font-size:.92rem;margin-top:.15rem}}
.shelf li p.used{{font-family:'Roboto Mono',monospace;font-size:.6rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}}
details{{margin-top:.3rem}}
summary{{font-family:'Roboto Mono',monospace;font-size:.62rem;letter-spacing:.1em;text-transform:uppercase;color:var(--steel);cursor:pointer}}
ul.ex{{list-style:none;margin:.3rem 0 0 .2rem}}
ul.ex li{{border:none;padding:.15rem 0;font-size:.86rem;line-height:1.4}}
ul.ex li a{{color:var(--steel)}}
.in{{font-family:'Roboto Mono',monospace;font-size:.7rem;color:var(--muted);margin-right:.3rem}}
.footer{{border-top:3px double var(--ink);padding-top:.7rem;margin-top:2rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:.3rem;font-family:'Roboto Mono',monospace;font-size:.63rem;color:var(--muted);letter-spacing:.07em}}
.footer a{{color:var(--steel)}}
</style>
<script src="../assets/sitenav.js" defer></script>
</head>
<body>
<div class="masthead">
  <div class="kicker">Statistics &middot; Explained &middot; Plainly</div>
  <div class="title"><a href="https://thesportspage.net/">The Sports Page</a></div>
</div>
<div class="paper">
  <h1>The Primers</h1>
  <div class="deck">Every issue rests on an idea. Here are all {n} of them, one short primer each. Start anywhere; each takes about two minutes. Under each one is every issue where we used that idea on a real game, a real team or a real player, so you can see it work.</div>
  <div class="toc">{toc}</div>
{shelves}
  <div class="footer">
    <span><a href="https://thesportspage.net/">Back to The Sports Page</a> &middot; <a href="../glossary.html">The Glossary</a> (the words on TV) &middot; <a href="https://pem725.github.io/GradStats-Book/" target="_blank" rel="noopener">The free textbook</a></span>
    <span>Built from the primers and the archive; updates itself</span>
  </div>
</div>
</body>
</html>
"""


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    from add_emblem import stamp
    page, _ = stamp(build())
    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur != page:
            print("concepts/index.html is stale; run scripts/build_concepts_index.py")
            sys.exit(1)
        print("concepts/index.html is current")
        return
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
