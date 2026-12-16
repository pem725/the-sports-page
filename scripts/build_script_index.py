#!/usr/bin/env python3
"""Every script, what it is for, and who calls it -> scripts/INDEX.md.

The editor, 2026-11-30: "I want all of the parts that are here not to be strays,
but to be functional. And if they're not functioning, fix them." A sweep that day
found one script that had not compiled since May (build_deeper_dives.py, which
had silently never produced its five pages) and 29 that nothing referenced.

A script's role is worked out from the repo where possible:
  daily      named in a GitHub Actions workflow
  library    imported or called by another script
  documented named in CLAUDE.md, SKILL.md, TASKS.md or tracking/
Everything else needs a hand-written role in ROLES below. A script with neither
is a STRAY, and `--check` exits 1 so it gets noticed instead of rotting.

    python3 scripts/build_script_index.py           # write scripts/INDEX.md
    python3 scripts/build_script_index.py --check   # compile everything; fail on a stray
"""
import ast
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
OUT = SCRIPTS / "INDEX.md"

# Hand-written roles for scripts the repo does not otherwise explain.
# receipt: produced the numbers for a published piece; rerun to reproduce it.
# tool:    run by hand when needed.
# bank:    analysis with no published piece yet; a story waiting to be written.
ROLES = {
    "build_eada_panel.py": ("tool", "Dept. of Education EADA files, 2002-03 to 2024-25 -> data/eada/eada-panel.csv, one row per school per year (traps in data/eada/eada-columns.md)"),
    "fetch_cfb_games.py": ("tool", "FBS regular-season and postseason games with opponents and sites, 2005 on (TASKS C7)"),
    "cfb_record_ratings.py": ("library", "Record, schedule, margin and SRS ratings, calibrated on 2005-25 bowls (bracket machine ladder)"),
    "fetch_cfp_byes.py": ("tool", "College playoff bye teams' first games and lines -> data/cfp-bye-games.json (Issue 227)"),
    "cfp_paths.py": ("library", "All 2,048 college playoff brackets: conditional, joint and marginal chances (Issue 228)"),
    "build_cfp_paths_page.py": ("tool", "Builds cfp-paths.html, the bracket machine, from the frozen snapshot"),
    "nfl_draft_dataset.py": ("receipt", "Issues on the Jets draft series (published/031-033)"),
    "render_issue_audio.py": ("tool", "Turn a published issue into a podcast MP3 (Piper TTS)"),
    "bometer_fetch.py": ("bank", "The Bometer: built, calibrated, found nothing to measure. A confession piece waiting"),
    "bometer_teams.py": ("bank", "The Bometer, team list (see bometer_fetch.py)"),
    "bometer_wiki.py": ("bank", "The Bometer, Wikipedia pulls (see bometer_fetch.py)"),
    "build_metric_icons.py": ("tool", "Icons for the Bometer and The Stack"),
    "edit_issue.py": ("tool", "Safe surgical edits to a published or queued issue"),
    "fetch_markets.py": ("receipt", "Issue on prediction markets (published/119-bet-became-a-stock)"),
    "win_prob_by_era.py": ("receipt", "Win-probability curve by era, part one of the win-probability pair"),
    "build_playoff_points.py": ("receipt", "Writes interactive/win-probability.html (win probability, part two)"),
    "cost_of_fandom.py": ("receipt", "published/166-cost-of-fandom"),
    "sub500_division.py": ("receipt", "published/165-sub-500-champion"),
    "coach_stabilization.py": ("bank", "How many games before a coach's record means anything; feeds the keep-or-fire piece"),
    "inherited_roster.py": ("receipt", "published/170-inherited-roster"),
    "hope_days.py": ("receipt", "published/172-hope-days"),
    "grade_picks.py": ("tool", "Grade pool picks against the line from a primary feed, into the picks ledger"),
    "title_odds.py": ("receipt", "published/178-book-it-bills-notre-dame"),
    "owner_succession.py": ("receipt", "published/194-owner-succession"),
    "questionable_plays.py": ("receipt", "published/202-questionable"),
    "fan_saturday.py": ("bank", "Expected vs granted rooting wishes for one fan base; a Sunday segment waiting"),
    "fuzzydot.py": ("library", "Fuzzy-dot scatter helper (used for 207's season dots)"),
    "build_talk_page.py": ("tool", "Build a talk's public page from its slide deck (talks/)"),
    "build_deeper_dives.py": ("tool", "Build the five Deeper Dive supplements (Issues #1, #7, #24, #26, #32)"),
    "regen_qr.sh": ("tool", "Regenerate assets/qr-code.png with its UTM tag"),
    "build_script_index.py": ("tool", "This index"),
    "fetch_marathon_depth.py": ("bank", "Marathon depth 2001-2026 from World Athletics lists; the front-got-faster piece (TASKS)"),
    "marathon_middle.py": ("bank", "Berlin finisher counts since 1974 and 2005-13 medians; the middle-got-slower piece (TASKS)"),
    "build_marathon_rank.py": ("tool", "Builds published/marathon-rank.html (where would your time have ranked?) from the marathon data"),
    "marathon_us_middle.py": ("bank", "Ten US marathons 2000-19 (Zenodo, CC-BY): middle slower, top 1% faster (TASKS)"),
}


def git_files(*pats):
    out = subprocess.run(["git", "ls-files", *pats], cwd=REPO, capture_output=True, text=True).stdout
    return [REPO / p for p in out.split()]


def purpose(path):
    if path.suffix == ".py":
        try:
            doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
        except SyntaxError:
            return "(does not compile)"
        if doc:
            return doc.strip().splitlines()[0].strip()[:140]
    for line in path.read_text(encoding="utf-8").splitlines()[1:8]:
        if line.startswith("#") and len(line) > 3:
            return line.lstrip("# ").strip()[:140]
    return ""


def main():
    check = "--check" in sys.argv
    scripts = [p for p in git_files("scripts/*.py", "scripts/*.sh") if p.parent == SCRIPTS]
    texts = {}
    for p in git_files("*.py", "*.sh", "*.yml", "*.md"):
        if "published" in p.parts or "data" in p.parts:
            continue
        try:
            texts[p] = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            pass

    pages = {}
    for p in git_files("published/*.html", "queue/*.html", "concepts/*.html", "*.html"):
        try:
            pages[p] = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            pass

    rows, strays, broken = [], [], []
    for s in sorted(scripts):
        name, mod = s.name, s.stem
        pat = re.compile(rf"(?<![\w-]){re.escape(name)}|\bimport {re.escape(mod)}\b|\bfrom {re.escape(mod)} import")
        callers = {p for p, t in texts.items() if p != s and pat.search(t)}
        rel = lambda p: p.relative_to(REPO).as_posix()
        if any(".github" in p.parts for p in callers):
            role = "daily"
        elif any(p.suffix in (".py", ".sh") for p in callers):
            role = "library"
        elif any(p.suffix == ".md" and "INDEX.md" != p.name for p in callers):
            role = "documented"
        elif name in ROLES:
            role = ROLES[name][0]
        elif any(name in t for t in pages.values()):
            role = "receipt"
            cites = sorted(p.relative_to(REPO).as_posix() for p, t in pages.items() if name in t)
            ROLES[name] = ("receipt", "Linked from " + ", ".join(cites[:3]) + (" ..." if len(cites) > 3 else ""))
        else:
            role = "STRAY"
            strays.append(name)
        note = ROLES.get(name, (None, ""))[1] or purpose(s)
        if s.suffix == ".py":
            try:
                compile(s.read_text(encoding="utf-8"), str(s), "exec")
            except SyntaxError:
                broken.append(name)
                note = "DOES NOT COMPILE. " + note
        rows.append((role, name, note))

    # Receipts (scripts/receipts/): each must compile and be named by a piece's
    # PUBLISH-META "receipt:" line; a helper (leading underscore) must be imported
    # by a receipt. Added 2026-11-30 with the receipts themselves.
    receipts = []
    rec_dir = SCRIPTS / "receipts"
    rtexts = {p: p.read_text(encoding="utf-8") for p in git_files("scripts/receipts/*.py")}
    for r in sorted(rtexts):
        name = f"receipts/{r.name}"
        try:
            compile(rtexts[r], str(r), "exec")
        except SyntaxError:
            broken.append(name)
        if r.name.startswith("_"):
            users = [q.name for q, t in rtexts.items() if q != r and re.search(rf"\bfrom {r.stem} import|\bimport {r.stem}\b", t)]
            who = ("helper for " + ", ".join(users)) if users else ""
        else:
            who = ", ".join(sorted(p.relative_to(REPO).as_posix() for p, t in pages.items()
                                   if f"receipt: scripts/{name}" in t))
        if not who:                                      # a piece still being drafted
            drafts = sorted(p.relative_to(REPO).as_posix() for p, t in texts.items()
                            if "tracking" in p.parts and f"scripts/{name}" in t)
            who = ("in drafting: " + ", ".join(drafts)) if drafts else ""
        if not who:
            strays.append(name)
            who = "STRAY: no piece names it"
        receipts.append((name, who))

    if check:
        for n in broken:
            print(f"BROKEN  scripts/{n}")
        for n in strays:
            print(f"STRAY   scripts/{n}  (give it a role in ROLES, or retire it)")
        print(f"{len(rows)} scripts and {len(receipts)} receipts; {len(broken)} broken; {len(strays)} strays")
        sys.exit(1 if broken or strays else 0)

    order = ["daily", "library", "documented", "tool", "receipt", "bank", "STRAY"]
    heads = {"daily": "Run by the daily publish", "library": "Used by other scripts",
             "documented": "Documented in CLAUDE.md, SKILL.md, TASKS.md or tracking/",
             "tool": "Tools, run by hand", "receipt": "Receipts: reproduce a published piece's numbers",
             "bank": "Story bank: analysis with no piece yet", "STRAY": "Strays: nobody knows why these exist"}
    lines = ["# Scripts index", "",
             "Generated by `python3 scripts/build_script_index.py`; do not edit by hand. "
             "`--check` fails on any script that does not compile or has no known role. "
             "Finished one-time jobs live in `scripts/retired/` (see its README).", ""]
    for r in order:
        group = [x for x in rows if x[0] == r]
        if not group:
            continue
        lines += [f"## {heads[r]} ({len(group)})", "", "| script | what it is for |", "|---|---|"]
        lines += [f"| `{n}` | {note.replace('|', '/')} |" for _, n, note in group]
        lines.append("")
    if receipts:
        lines += [f"## Receipts: scripts that re-run a piece's printed numbers ({len(receipts)})", "",
                  "Checked before publishing by `check_receipts.py`. See CLAUDE.md, "
                  "\"No number without a receipt\".", "", "| receipt | named by |", "|---|---|"]
        lines += [f"| `{n}` | {w} |" for n, w in receipts]
        lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}: {len(rows)} scripts, {len(strays)} strays, {len(broken)} broken")


if __name__ == "__main__":
    main()
