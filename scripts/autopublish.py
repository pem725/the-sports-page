#!/usr/bin/env python3
"""
autopublish.py — Deterministic Mon-Sat publisher for The Sports Page.

Reads the queue, updates metadata, inserts into index.html, moves the file,
commits, and pushes. No AI, no web calls, no dependencies beyond stdlib.

Usage:
    python scripts/autopublish.py            # live publish
    python scripts/autopublish.py --dry-run  # preview without changes
"""

import datetime
import html
import os
import re
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE_DIR = os.path.join(REPO, "queue")
PUBLISHED_DIR = os.path.join(REPO, "published")
INDEX_HTML = os.path.join(REPO, "index.html")
QUEUE_ORDER = os.path.join(REPO, "QUEUE_ORDER.txt")
CLAUDE_MD = os.path.join(REPO, "CLAUDE.md")

# Load the silly-Latin label generator and Almanac block helpers.
# These live in the same directory; sys.path is fine here.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from almanac import silly_label, almanac_html, ALMANAC_CSS  # noqa: E402

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run(cmd, check=True):
    """Run a shell command from the repo root."""
    return subprocess.run(
        cmd, shell=True, cwd=REPO, capture_output=True, text=True, check=check
    )


# Steps that must not abort a publish, but must never fail silently either.
# The issue still ships; main() exits non-zero at the very end (after the push)
# so GitHub Actions emails a real alert instead of reporting a green run.
SOFT_FAILURES = []


def run_soft(cmd, label, expect_file=None):
    """Run a non-fatal build step and actually verify it worked.

    The previous version wrapped `run(..., check=False)` in a try/except. Because
    check=False never raises, the except was dead code and the success message
    printed unconditionally — so a broken step reported "rendered" for months.
    Verify the return code AND, when given, that the artefact exists on disk.
    """
    res = run(cmd, check=False)
    ok = res.returncode == 0
    if ok and expect_file:
        ok = os.path.isfile(os.path.join(REPO, expect_file))
    if ok:
        print(f"{label}: ok")
        return True
    detail = (res.stderr or res.stdout or "").strip().splitlines()
    tail = detail[-1] if detail else f"exit {res.returncode}"
    if expect_file and res.returncode == 0:
        tail = f"command succeeded but {expect_file} was not created"
    print(f"WARNING — {label} FAILED: {tail}", file=sys.stderr)
    SOFT_FAILURES.append(f"{label}: {tail}")
    return False


def fail(msg):
    """Print error, create a GitHub issue (if gh is available), and exit."""
    print(f"ERROR: {msg}", file=sys.stderr)
    today = datetime.date.today().strftime("%Y-%m-%d")
    title = f"Publish failure: {today}"
    body = f"Autopublish script failed.\n\n**Error:** {msg}\n\n**Date:** {today}"
    run(
        f'gh issue create --title "{title}" --label "publish-failure" --body "{body}"',
        check=False,
    )
    sys.exit(1)


def safe_push(today):
    """Push to origin/main, tolerant of lost races and transient blips.

    GitHub's scheduled runs fire late and stack, so two runners can pass the
    startup idempotency guard before either commits, then both try to push.
    The loser's push is rejected as non-fast-forward. That is NOT a failure —
    the day's issue is out — so we detect it with the same guard and exit 0
    instead of filing a spurious publish-failure issue (the cause of the
    same-day duplicate failures seen on 2026-06-29). A genuinely transient
    error (a network blip, origin unchanged) is retried with backoff.

    Note: a runner-acquisition failure ("job not acquired by Runner") happens
    BEFORE any step runs and cannot be retried here — the multiple cron entries
    plus this guard are what make that harmless (a later run publishes instead).
    """
    for attempt in range(3):
        result = run("git push origin main", check=False)
        if result.returncode == 0:
            return
        # Push failed. If another runner already published today's issue, our
        # work is redundant, not broken — exit cleanly. (already_published_today
        # fetches origin first, so it sees the winner's commit.)
        if already_published_today(today):
            print("Another runner published first — our push is redundant. "
                  "Exiting cleanly.")
            sys.exit(0)
        # Someone else pushed (a human commit, a refresh). Retrying the same
        # push can never succeed -- that is how 2026-11-28 failed three times in
        # a row. Replay our commit on top of theirs, then retry. If the rebase
        # conflicts (a human edited the same lines), abort and fail loudly.
        if "non-fast-forward" in result.stderr or "fetch first" in result.stderr:
            rb = run("git pull --rebase origin main", check=False)
            if rb.returncode != 0:
                run("git rebase --abort", check=False)
                fail(f"push rejected and rebase conflicted: {rb.stderr.strip()}")
            print(f"push attempt {attempt + 1}/3 rejected; rebased onto origin, retrying...",
                  file=sys.stderr)
            continue
        # Otherwise treat it as transient and retry after a short backoff.
        print(f"push attempt {attempt + 1}/3 failed; retrying...",
              file=sys.stderr)
        time.sleep(5 * (attempt + 1))
    fail(f"git push failed after 3 attempts: {result.stderr.strip()}")


def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------------------------------------------------------------------
# Step 0: Day-of-week gate
# ---------------------------------------------------------------------------

# Nothing goes out before 4:30am Eastern on a scheduled run. GitHub cron is
# in UTC and ignores daylight saving, so the 06:07 UTC slot that meant 2:07am
# in summer means 1:07am in winter. All November the crons ran hours late and
# hid it; on 2026-12-02 one fired on time and published #247 at 1:08am. The
# runner keeps Eastern time (TZ in the workflow), so this check moves with DST
# and the crons never need retuning. A manual dispatch (the editor's nudge)
# is never held.
EARLIEST_ET = datetime.time(4, 30)


def too_early(now=None):
    now = now or datetime.datetime.now()
    return (os.environ.get("GITHUB_EVENT_NAME") == "schedule"
            and now.time() < EARLIEST_ET)


def check_day():
    today = datetime.date.today()
    if today.weekday() == 6:  # Sunday = 6
        print("Today is Sunday. Skipping — Sunday Editions are manual.")
        sys.exit(0)
    return today


def missed_days(today, lookback=4):
    """Publishing days in the recent past with no issue on them.

    THE GAP THIS CLOSES. Double-fires are guarded twice over (a startup check and
    a recheck after a failed push) and a misfire is loud, because a broken run
    opens an issue. A NON-fire is silent: if GitHub's scheduler drops a slot
    entirely -- which it did on 2026-08-28 -- nothing publishes, nothing fails,
    and nobody is told. The newsletter just misses a day.

    Rather than add a second schedule that would inherit the same unreliability,
    this piggybacks on a run that is already happening and looks BACKWARDS. A late
    run still catches the day before it.
    """
    gaps = []
    for back in range(1, lookback + 1):
        d = today - datetime.timedelta(days=back)
        if d.weekday() == 6:          # Sundays are meant to be empty
            continue
        res = subprocess.run(
            ['git', 'log', 'origin/main',
             f'--since={d:%Y-%m-%d} 00:00', f'--until={d:%Y-%m-%d} 23:59',
             '--grep=^Publish ', '--oneline'],
            capture_output=True, text=True, cwd=REPO)
        if not res.stdout.strip():
            gaps.append(d)
    return gaps


def report_missed(gaps):
    """One issue per missed day, and never a duplicate.

    Deliberately does NOT try to back-fill by publishing two issues. A missed day
    is a missed email; a double send is a worse one, and the reader cannot tell
    the first from a mistake.
    """
    for d in gaps:
        title = f"Missed publish: {d:%Y-%m-%d}"
        found = subprocess.run(
            ['gh', 'issue', 'list', '--state', 'all', '--search', title, '--json', 'title'],
            capture_output=True, text=True, cwd=REPO)
        if title in (found.stdout or ""):
            print(f"  (already reported {d:%Y-%m-%d})")
            continue
        body = (f"No `Publish Issue #` commit landed on **{d:%A %d %B %Y}**, which was a "
                f"publishing day.\n\nDetected by the next run's backward check. Nothing was "
                f"back-filled on purpose: a missed day costs one email, a double send costs "
                f"trust.\n\nMost likely cause is GitHub's scheduler dropping the slot. The "
                f"reliable remedy is an external nudge:\n\n```\ngh workflow run autopublish.yml "
                f"-R pem725/the-sports-page\n```")
        subprocess.run(['gh', 'issue', 'create', '--title', title,
                        '--label', 'publish-failure', '--body', body],
                       capture_output=True, text=True, cwd=REPO)
        print(f"  REPORTED a missed publishing day: {d:%A %Y-%m-%d}")


def already_published_today(today):
    """Return True if a 'Publish Issue #' commit landed on main today.

    Uses commit author date (%ad, short form) so timezone-aware comparison
    against today's local date works. Fetches first so a concurrent push
    from another runner is visible.
    """
    run("git fetch origin main", check=False)
    today_str = today.strftime("%Y-%m-%d")
    result = run(
        f'git log origin/main --since="{today_str} 00:00" '
        f'--grep="^Publish Issue #" --pretty=format:%H',
        check=False,
    )
    if result.stdout.strip():
        return True
    # Also ask the archive: if the newest entry already carries today's date,
    # today's issue exists even if its commit landed "yesterday". On 2026-11-30
    # a cron 13 hours late published Tuesday's issue (dated December 1) at
    # 7:13pm Monday ET; without this, Tuesday's runs would publish a second one.
    try:
        index = open("index.html", encoding="utf-8").read()
        m = re.search(r'class="issue-date">([^<]+)<', index)
        if m and m.group(1).strip() == today.strftime("%B %-d, %Y"):
            return True
    except OSError:
        pass
    return False


# ---------------------------------------------------------------------------
# Step 1: Pick the next file from the queue
# ---------------------------------------------------------------------------

def score_check(path):
    """Run check_scores.py on a piece about to publish. Returns the report text
    if it found a WRONG score, record or feed disagreement, else None.

    Added 2026-11-02 after Sunday Edition 030 printed the Notre Dame-Navy
    halftime score wrong twice and an 8-1 record that was 7-1. A failure only
    skips this piece: the next one in the queue goes out instead and a GitHub
    issue names the bad number. If the checker itself breaks (a feed down, a
    timeout), it never blocks the paper -- exit 1 is the only verdict obeyed."""
    try:
        p = subprocess.run([sys.executable, "scripts/check_scores.py", "--quiet", path],
                           capture_output=True, text=True, timeout=600)
    except Exception as ex:
        print(f"  score check could not run ({ex}); publishing without it")
        return None
    if p.returncode == 1:
        return p.stdout.strip()
    if p.returncode not in (0, 1):
        print(f"  score check errored (exit {p.returncode}); publishing without it")
    return None


def receipt_check(path):
    """Run check_receipts.py: every number marked data-claim must match the value
    its receipt script computes. Added 2026-11-30 after four published estimates
    (Issues #1, #24, #26, #32) disagreed with the code that was meant to produce
    them. Same contract as score_check: exit 1 holds the piece; a checker that
    cannot run never blocks the paper."""
    try:
        p = subprocess.run([sys.executable, "scripts/check_receipts.py", path],
                           capture_output=True, text=True, timeout=900)
    except Exception as ex:
        print(f"  receipt check could not run ({ex}); publishing without it")
        return None
    if p.returncode == 1:
        return p.stdout.strip()
    if p.returncode not in (0, 1):
        print(f"  receipt check errored (exit {p.returncode}); publishing without it")
    return None


def report_score_skip(filename, report):
    today = datetime.date.today().strftime("%Y-%m-%d")
    body = (f"The score check held back `{filename}` today and the next piece in the queue "
            f"was published instead. Fix the number (or mark a deliberate quote with "
            f'data-scorecheck="skip") and it goes out on the next run.\n\n```\n{report[-3000:]}\n```')
    subprocess.run(["gh", "issue", "create", "--title", f"Score check held {filename}: {today}",
                    "--label", "publish-failure", "--body", body], check=False)


def pick_file(last_topic):
    """Read QUEUE_ORDER.txt and return (filename, full_path) for the next
    publishable file, respecting the variety rule."""
    if not os.path.isfile(QUEUE_ORDER):
        fail("QUEUE_ORDER.txt not found.")

    lines = [l.strip() for l in read_file(QUEUE_ORDER).splitlines() if l.strip()]
    if not lines:
        fail("QUEUE_ORDER.txt is empty — no articles to publish.")

    for filename in lines:
        if filename.startswith("sunday-"):
            continue
        path = os.path.join(QUEUE_DIR, filename)
        if not os.path.isfile(path):
            print(f"  Skipping {filename} (file not in queue/)")
            continue

        # Check for Sal byline — never auto-publish Sal, with ONE exception.
        #
        # `sal_approved: YYYY-MM-DD` in PUBLISH-META lets the bot publish a Sal
        # column on that exact date and no other. Added 2026-10-25 on the
        # editor's instruction, for Sal's Peralta column on 10-27: Sal had to
        # land between two CFB pieces, on a weekday morning nobody could be at a
        # keyboard. The default stays "never": the editor types the date into
        # the piece, so it is a recorded, single-day choice -- a missed day does
        # not roll forward, it simply goes back to being skipped.
        content = read_file(path)
        if re.search(r'By\s+Sal\b', content, re.IGNORECASE):
            approved = str(parse_meta(content).get("sal_approved", "")).strip()
            if approved != datetime.date.today().isoformat():
                note = f" (approved for {approved}, not today)" if approved else ""
                print(f"  Skipping {filename} (Sal byline — requires manual publish){note}")
                continue
            print(f"  {filename}: Sal byline, but sal_approved is today ({approved}) "
                  f"— publishing by the editor's dated approval.")

        # Variety check.
        #
        # The editor can overrule this per file with `allow_clash: true` in
        # PUBLISH-META. That exists because on 2026-09-15 the editor explicitly
        # asked for a CFB piece to follow a CFB piece, and this check silently
        # skipped it and published something else -- the automation vetoed a
        # human decision and nobody found out until the queue was inspected.
        #
        # The flag is deliberately per-file and must be typed into the piece, so
        # an override is always a recorded choice rather than a standing
        # exemption. It is announced loudly here so a skim of the log shows it.
        meta = parse_meta(content)
        topic = meta.get("topic", "")
        allow_clash = str(meta.get("allow_clash", "")).strip().lower() in ("true", "yes", "1")
        if topic and topic.lower() == last_topic.lower():
            if allow_clash:
                print(f"  {filename}: same topic as yesterday ({topic}), "
                      f"but allow_clash is set — publishing anyway by editorial override.")
            else:
                print(f"  Skipping {filename} (same topic as yesterday: {topic})")
                continue

        bad = score_check(path)
        if bad:
            print(f"  Skipping {filename} (score check failed):\n{bad}")
            report_score_skip(filename, bad)
            continue

        bad = receipt_check(path)
        if bad:
            print(f"  Skipping {filename} (receipt check failed):\n{bad}")
            report_score_skip(filename, "RECEIPT CHECK (scripts/check_receipts.py)\n" + bad)
            continue

        return filename, path

    fail("No publishable file found in QUEUE_ORDER.txt after variety/Sal checks.")


# ---------------------------------------------------------------------------
# Step 2: Parse metadata from queue file
# ---------------------------------------------------------------------------

def parse_meta(content):
    """Extract PUBLISH-META comment block from HTML content."""
    m = re.search(r'<!--\s*PUBLISH-META\s*\n(.*?)\n\s*-->', content, re.DOTALL)
    if not m:
        return {}
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip().lower()] = val.strip()
    return meta


def parse_tags(tags_str):
    """Parse 'MLB:mlb, Analytics, CFB:cfb' into [(text, css_class), ...]"""
    tags = []
    for part in tags_str.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            text, css = part.rsplit(":", 1)
            tags.append((text.strip(), css.strip()))
        else:
            tags.append((part, ""))
    return tags


# ---------------------------------------------------------------------------
# Step 3: Extract headline and deck from the HTML
# ---------------------------------------------------------------------------

def extract_headline(content):
    """Get text from the headline, stripping HTML tags.

    Accept either <h1 class="hed"> (older issues) or <h2 class="hed">
    (newer Python-templated issues) — same tolerance as generate_rss.py.
    The backreference guarantees the closing tag matches the opening one.
    """
    m = re.search(r'<(h[12])\s+class="hed"[^>]*>(.*?)</\1>', content, re.DOTALL)
    if not m:
        fail("Could not find <h1/h2 class=\"hed\"> in the article.")
    raw = m.group(2).strip()
    # Keep the raw HTML for the index entry (it has &rsquo; etc.)
    return raw


def extract_deck(content):
    """Get text from the deck.

    Accept either <div class="deck"> (older) or <p class="deck"> (newer),
    matching generate_rss.py.
    """
    m = re.search(r'<(div|p)\s+class="deck"[^>]*>\s*(.*?)\s*</\1>',
                  content, re.DOTALL)
    if not m:
        fail("Could not find <div/p class=\"deck\"> in the article.")
    return m.group(2).strip()


# ---------------------------------------------------------------------------
# Step 4: Derive issue number from index.html
# ---------------------------------------------------------------------------

def get_next_issue_number():
    idx = read_file(INDEX_HTML)
    count = len(re.findall(r'class="issue-num"', idx))
    return count + 1


# ---------------------------------------------------------------------------
# Step 5: Get last published topic from index.html
# ---------------------------------------------------------------------------

def get_last_topic():
    """Extract the topic of the most recent issue in index.html.
    Checks data-topic attribute first (set by autopublish), falls back to first tag text."""
    idx = read_file(INDEX_HTML)
    # Try data-topic on the first issue div
    m = re.search(r'<div class="issue"[^>]*data-topic="([^"]*)"', idx)
    if m:
        return m.group(1)
    # Fallback: first tag text from the most recent issue
    m = re.search(r'<div class="issue-tags">\s*(.*?)\s*</div>', idx, re.DOTALL)
    if not m:
        return ""
    tags = re.findall(r'class="tag[^"]*">(.*?)</span>', m.group(1))
    return tags[0] if tags else ""


# ---------------------------------------------------------------------------
# Step 6: Update issue number and date in the article HTML
# ---------------------------------------------------------------------------

def update_deeper(content, issue_num, today):
    """Update Issue No. references and date in a Deeper Dive companion.
    Preserves the Deeper Dive's distinctive title (e.g., 'Deeper Dive — ...')."""
    date_str = today.strftime("%B %-d, %Y")
    content = re.sub(r'(Vol\. I, No\.|Issue No\.)\s*[_\d]+', lambda m: f'{m.group(1)} {issue_num}', content)
    content = re.sub(r'Issue\s*#\s*\[TBD\]', f'Issue #{issue_num}', content)
    # Scope the date substitution to the datebar only — never the body — so
    # historical dates in the companion's text are never overwritten.
    # The day is REQUIRED. When it was optional, "August 2014 to October 2026" in
    # a byline (a data range, not a date) became "October 19, 2026 to October 19,
    # 2026" in Issue #205. Placeholders always carry a day or "__".
    date_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(?:_+|\d{1,2}),?\s*\d{4}'

    def _stamp_dates(m):
        return re.sub(date_pattern, date_str, m.group(0))

    for pattern, limit in ((r'<div class="datebar">.*?</div>', 1),
                           (r'<div class="footer">.*?</div>', 0),
                           (r'<div class="byline">.*?</div>', 0)):
        content = re.sub(pattern, _stamp_dates, content, count=limit,
                         flags=re.DOTALL)
    content = content.replace('TODO_DATE', date_str)   # see update_article
    content = re.sub(r'Companion to Issue\s+_+', f'Companion to Issue {issue_num}', content)
    return content


def update_article(content, issue_num, today):
    date_str = today.strftime("%B %-d, %Y")  # e.g., "April 18, 2026"

    # Update <title>
    content = re.sub(
        r'<title>.*?</title>',
        f'<title>The Sports Page — Vol. I, No. {issue_num} — {date_str}</title>',
        content,
    )

    # Update the issue number in the datebar/footer. Journal style is
    # "Vol. I, No. NN"; also accept legacy "Issue No. NN", keeping whichever
    # label the file uses. Handles "__", "[TBD]", "TODO_NN" and existing digits.
    # [TBD] was missing from this class for a long time, which is how
    # "Vol. I, No. [TBD]" ended up in the masthead of two live issues.
    #
    # TODO_NN was missing for longer and was worse: it is the token
    # queue/_TEMPLATE.html actually emits, so every issue drafted from the
    # current template was unpublishable. On 2026-10-02 all five slots failed
    # and #188 did not go out. THE TEMPLATE AND THE PUBLISHER HAD DRIFTED APART
    # -- the template was updated to a new placeholder and this regex was not.
    # The post-substitution guard caught it and refused to ship a page reading
    # "Vol. I, No. TODO_NN", which is the guard doing its job exactly right;
    # the fault was upstream of it.
    content = re.sub(
        r'(Vol\. I, No\.|Issue No\.)\s*(?:\[TBD\]|TODO_NN|[_\d]+)',
        lambda m: f'{m.group(1)} {issue_num}',
        content,
    )
    content = re.sub(r'Companion to Issue\s+_+', f'Companion to Issue {issue_num}', content)

    # Update the publish date ONLY inside the datebar span. A document-wide
    # date regex previously clobbered historical dates in the article body —
    # the Memorial Day roll of honor (Issue #58) had all twelve death dates
    # overwritten with the publish date. Scope strictly to the datebar; the
    # <title> date is already handled above.
    # The day is REQUIRED. When it was optional, "August 2014 to October 2026" in
    # a byline (a data range, not a date) became "October 19, 2026 to October 19,
    # 2026" in Issue #205. Placeholders always carry a day or "__".
    date_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(?:_+|\d{1,2}),?\s*\d{4}'

    def _stamp_dates(m):
        return re.sub(date_pattern, date_str, m.group(0))

    # The date is stamped into three containers, not one. All three are
    # furniture -- masthead, dateline, credit line -- so a date regex is safe
    # inside them and unsafe outside them. Only the datebar was covered before,
    # which is how nine issues shipped a footer reading "June __, 2026" and one
    # carried it in the byline. Note the footer is NOT count=1: a couple of
    # layouts carry the dateline in more than one span.
    for pattern, limit in ((r'<div class="datebar">.*?</div>', 1),
                           (r'<div class="footer">.*?</div>', 0),
                           (r'<div class="byline">.*?</div>', 0)):
        content = re.sub(pattern, _stamp_dates, content, count=limit,
                         flags=re.DOTALL)

    # The literal token TODO_DATE is replaced EVERYWHERE, not scoped like the
    # date pattern above, and the difference is deliberate. The month-name
    # pattern has to be scoped because it matches real prose -- it once
    # overwrote all twelve death dates in the Memorial Day roll of honour.
    # "TODO_DATE" matches nothing but itself, so scoping it bought no safety
    # and cost coverage: the token also appears in the article FOOTER dateline,
    # outside the datebar, where it shipped unreplaced to readers in 21
    # published issues before anyone noticed.
    content = content.replace('TODO_DATE', date_str)

    # Safety net: if the publish date now appears suspiciously often, the
    # body was likely clobbered. Abort rather than publish bad dates.
    if content.count(date_str) > 6:
        fail(
            f'Publish date "{date_str}" appears {content.count(date_str)} times '
            f'after substitution — likely a date-clobbering bug. Aborting.'
        )

    # Remove the PUBLISH-META comment from the published file (cleanup)
    receipt = parse_meta(content).get("receipt")
    content = re.sub(r'<!--\s*PUBLISH-META\s*\n.*?\n\s*-->\s*\n?', '', content, flags=re.DOTALL)
    # Keep the receipt line, though. Stripping it orphaned every receipt the day
    # its piece went out (build_script_index.py called 214-216 strays on
    # 2026-12-02). It sits in <head>, which the feed and the email never copy.
    if receipt and "<!-- receipt:" not in content:
        content = content.replace("</head>", f"<!-- receipt: {receipt} -->\n</head>", 1)

    # ---- Milestone-only: silly label + Almanac block ----
    # Non-milestone issues skip all three injections and ship plain.
    label = silly_label(issue_num)
    if label is not None:
        # Append " &middot; The XYZennial Edition" to the kicker
        edition = f"The {label} Edition"
        content = re.sub(
            r'(<div class="kicker">)([^<]*?)(</div>)',
            lambda m: f'{m.group(1)}{m.group(2).rstrip()} &middot; {edition}{m.group(3)}',
            content,
            count=1,
        )

        # Inject the Almanac CSS into the <style> block (before </style>)
        content = content.replace(
            '</style>',
            ALMANAC_CSS.rstrip() + '\n</style>',
            1,
        )

        # Inject the Almanac HTML block right above the article footer
        almanac = almanac_html(issue_num, today)
        if almanac is not None:
            content = re.sub(
                r'(<div class="footer">)',
                almanac + '\n\n' + r'\1',
                content,
                count=1,
            )

    return content


# ---------------------------------------------------------------------------
# Step 7: Insert new entry into index.html
# ---------------------------------------------------------------------------

def insert_index_entry(issue_num, today, filename, headline, deck, tags, topic):
    date_str = today.strftime("%B %-d, %Y")

    # Build tags HTML
    tag_spans = []
    for text, css in tags:
        cls = f'tag {css}' if css else 'tag'
        tag_spans.append(f'          <span class="{cls}">{text}</span>')
    tags_html = "\n".join(tag_spans)

    entry = f"""    <div class="issue" data-topic="{topic}">
      <div class="issue-num">{issue_num}</div>
      <div class="issue-body">
        <div class="issue-date">{date_str}</div>
        <div class="issue-hed"><a href="published/{filename}">{headline}</a></div>
        <div class="issue-deck">{deck}</div>
        <div class="issue-tags">
{tags_html}
        </div>
      </div>
    </div>

"""

    idx = read_file(INDEX_HTML)
    # Insert right after <div class="issues">
    marker = '<div class="issues">'
    pos = idx.find(marker)
    if pos == -1:
        fail('Could not find <div class="issues"> in index.html')
    insert_at = pos + len(marker) + 1  # after the newline
    idx = idx[:insert_at] + "\n" + entry + idx[insert_at:]
    write_file(INDEX_HTML, idx)


# ---------------------------------------------------------------------------
# Step 8: Update QUEUE_ORDER.txt
# ---------------------------------------------------------------------------

def remove_from_queue_order(filename):
    lines = read_file(QUEUE_ORDER).splitlines()
    lines = [l for l in lines if l.strip() != filename]
    write_file(QUEUE_ORDER, "\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# Step 9: Update CLAUDE.md current state
# ---------------------------------------------------------------------------

def update_claude_md(issue_num, filename, headline_plain, today):
    md = read_file(CLAUDE_MD)
    date_str = today.strftime("%B %-d, %Y")

    # List remaining queue files
    remaining = sorted(os.listdir(QUEUE_DIR)) if os.path.isdir(QUEUE_DIR) else []
    remaining = [f for f in remaining if f.endswith(".html") and f != filename]
    queue_desc = f"{len(remaining)} articles ready ({', '.join(f.replace('.html','') for f in remaining)})" if remaining else "empty"

    # Update published count
    md = re.sub(r'Published:\s*\d+\s*issues.*', f'Published: {issue_num} issues (#1-{issue_num})', md)
    # Update queue
    md = re.sub(r'Queue:\s*.*', f'Queue: {queue_desc}', md)
    # Update goal
    md = re.sub(r'Goal:\s*\d+\s*issues.*', f'Goal: {500 - issue_num} issues remaining of 500', md)
    # Update last published
    md = re.sub(
        r'Last published:.*',
        f'Last published: Issue #{issue_num} — "{headline_plain}" ({filename}) on {date_str}',
        md,
    )

    write_file(CLAUDE_MD, md)


# ---------------------------------------------------------------------------
# Step 10: Cross-reference check
# ---------------------------------------------------------------------------

def check_cross_references(content, issue_num):
    """Warn about references to unpublished issues."""
    refs = re.findall(r'Issue\s*#?\s*(\d+)', content)
    warnings = []
    for ref in refs:
        ref_num = int(ref)
        if ref_num >= issue_num:
            warnings.append(f"  Warning: references Issue #{ref_num} which is not yet published")
    return warnings


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    dry_run = "--dry-run" in sys.argv

    print("=" * 60)
    print("The Sports Page — Autopublish")
    print("=" * 60)

    # Step 0: Day check
    today = check_day()
    print(f"Date: {today.strftime('%A, %B %-d, %Y')}")

    if too_early():
        print(f"Scheduled run at {datetime.datetime.now():%H:%M} ET, before "
              f"{EARLIEST_ET:%H:%M}. A later slot will publish. Skipping.")
        sys.exit(0)

    # Step 0.5: Idempotency guard — bail if another runner already published today
    if already_published_today(today):
        print("An issue has already been published today. Skipping.")
        sys.exit(0)

    # Step 0.6: Look BACKWARDS for days that silently produced nothing. Never
    # fatal — a reporting failure must not stop today's issue going out.
    try:
        gaps = missed_days(today)
        if gaps:
            print(f"WARNING: {len(gaps)} publishing day(s) with no issue: "
                  + ", ".join(f"{d:%a %d %b}" for d in gaps))
            if not dry_run:
                report_missed(gaps)
        else:
            print("Backward check: no missed publishing days.")
    except Exception as exc:                    # noqa: BLE001
        print(f"Backward check skipped: {type(exc).__name__}: {exc}")

    # Step 1: Get last topic and pick file
    last_topic = get_last_topic()
    print(f"Last published topic: {last_topic or '(none)'}")

    filename, filepath = pick_file(last_topic)
    print(f"Selected: {filename}")

    # Step 2: Parse metadata
    content = read_file(filepath)

    # Guardrail for the pre-written frames in frames/. Those are drafted ahead of
    # an event with {{SLOTS}} where the numbers go. Publishing one half-filled
    # would put literal "{{HOME_TEAM}}" on the live site, so refuse outright —
    # this is a hard fail, not a soft warning.
    slots = sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}", content)))
    if slots:
        fail(f"{filename} still has {len(slots)} unfilled frame slot(s): "
             f"{', '.join(slots[:6])}{' …' if len(slots) > 6 else ''}. "
             f"Fill them (or drop the file from QUEUE_ORDER) before it can publish.")

    meta = parse_meta(content)
    topic = meta.get("topic", "Unknown")
    tags_str = meta.get("tags", topic)
    tags = parse_tags(tags_str)
    print(f"Topic: {topic}")
    print(f"Tags: {[t[0] for t in tags]}")

    if not meta:
        fail(f"{filename} is missing PUBLISH-META comment. Add metadata before publishing.")

    # Step 3: Extract headline and deck
    headline = extract_headline(content)
    deck = extract_deck(content)
    # Plain-text headline for commit message and CLAUDE.md
    headline_plain = re.sub(r'<[^>]+>', '', html.unescape(headline))
    print(f"Headline: {headline_plain[:80]}...")

    # Step 4: Get issue number
    issue_num = get_next_issue_number()
    print(f"Issue number: #{issue_num}")

    # Step 5: Cross-reference check
    warnings = check_cross_references(content, issue_num)
    for w in warnings:
        print(w)

    # Step 6: Update the article HTML
    updated_content = update_article(content, issue_num, today)

    # Inject the day's "What to Watch" block, if one was generated. Keyed on an
    # explicit marker rather than inferred from the markup: a regex aimed at a
    # <div> once ate two figures in this repo, so nothing here guesses. If the
    # block is missing or generation failed, the marker is simply removed and the
    # issue ships without it -- a leverage table is never worth blocking a publish.
    watch_path = os.path.join(REPO, "data", "daily-watch.html")
    if "<!-- WATCH_BLOCK -->" in updated_content:
        if os.path.exists(watch_path):
            with open(watch_path, encoding="utf-8") as _f:
                block = _f.read().strip()
            updated_content = updated_content.replace("<!-- WATCH_BLOCK -->", block, 1)
            print("  injected the What to Watch block")
        else:
            updated_content = updated_content.replace("<!-- WATCH_BLOCK -->", "", 1)
            print("  no What to Watch block available; marker removed")

    # Post-substitution guard. The check further up runs on the file as drafted,
    # where TODO_DATE is a legitimate placeholder waiting to be filled. This one
    # runs on what is about to be written, and asks the only question that
    # matters to a reader: is there a placeholder still visible on the page?
    # Added after TODO_DATE shipped in the footer of 21 issues.
    leftovers = sorted(set(re.findall(r"TODO_[A-Z0-9_]+|\{\{[A-Z0-9_]+\}\}|\[TBD\]",
                                      updated_content)))
    if leftovers:
        fail(f"{filename} still contains {len(leftovers)} placeholder(s) AFTER "
             f"substitution: {', '.join(leftovers)}. Something the stamping step "
             f"was supposed to fill did not get filled. Not publishing.")

    if dry_run:
        print("\n--- DRY RUN ---")
        print(f"Would publish: {filename} as Issue #{issue_num}")
        print(f"Headline: {headline_plain}")
        print(f"Tags: {tags_str}")
        print("No changes made.")
        return

    # Write the updated article
    write_file(filepath, updated_content)

    # Step 7: Insert into index.html
    insert_index_entry(issue_num, today, filename, headline, deck, tags, topic)
    print("Updated index.html")

    # Step 8: Move file
    run(f'git mv "queue/{filename}" "published/{filename}"')
    print(f"Moved queue/{filename} → published/{filename}")

    # Step 8.5: Move Deeper Dive companion if one exists
    deeper_filename = filename.replace(".html", "-deeper.html")
    deeper_path = os.path.join(QUEUE_DIR, deeper_filename)
    deeper_published = False
    if os.path.isfile(deeper_path):
        deeper_content = read_file(deeper_path)
        deeper_content = update_deeper(deeper_content, issue_num, today)
        write_file(deeper_path, deeper_content)
        run(f'git mv "queue/{deeper_filename}" "published/{deeper_filename}"')
        deeper_published = True
        print(f"Moved queue/{deeper_filename} → published/{deeper_filename}")

    # Step 8.6: The emblem. Every committed page carries it (editor, 2026-10-15),
    # and stamping is idempotent, so running it on every publish costs nothing and
    # catches a queue file written without it. Soft: a missing logo never blocks
    # an issue.
    emblem_files = f'"published/{filename}"' + (f' "published/{deeper_filename}"' if deeper_published else "")
    run_soft(f'python3 scripts/add_emblem.py {emblem_files}', "Emblem")

    # Step 8.5: Readability. A WARNING, never a block — the issue is already
    # written and the day's publication should not hang on a style score. But the
    # warning is real: it lands in SOFT_FAILURES, so main() exits non-zero and
    # GitHub Actions sends the alert email, which is the monitoring signal we
    # actually want. Target is sixth-grade; see the first Editorial Rule.
    run_soft(f'python3 scripts/check_readability.py --quiet "published/{filename}"',
             f"readability (target grade 6) for {filename}")

    # Step 8.55: THE COPY EDIT, run on the file as it will actually ship. Added
    # 2026-09-25 on the editor's instruction: "we need a copy editor, someone that
    # looks at the final copy edit before it goes to print."
    #
    # It runs AFTER the move into published/ and after the date and issue number
    # are stamped, because that is the object a reader gets. Running it on the
    # queue file would miss anything the publisher itself introduces.
    #
    # Soft, like readability: the issue is written and the day should not hang on
    # it. But it lands in SOFT_FAILURES, so the run exits non-zero and the alert
    # email arrives -- which is the monitoring signal the editor asked us to keep.
    run_soft(f'python3 scripts/check_layout.py "published/{filename}"',
             f"layout / copy edit for {filename}")

    # Step 8.6: Render the per-issue Open Graph card (1200×630 PNG).
    # Must run BEFORE the share-section refresh so the inject step picks up
    # the new card path. Non-fatal if Pillow / fonts unavailable.
    run_soft(f'python3 scripts/generate_og_images.py "{filename}"',
             f"OG card for {filename}",
             expect_file=f'assets/og/{filename.replace(".html", ".png")}')
    if deeper_published:
        run_soft(f'python3 scripts/generate_og_images.py "{deeper_filename}"',
                 f"OG card for {deeper_filename}",
                 expect_file=f'assets/og/{deeper_filename.replace(".html", ".png")}')

    # Step 8.65: Rasterize the issue's chart figure(s) to PNG so they survive
    # email clients that strip inline SVG (Gmail, Outlook). Uses headless
    # Chrome, which IS available on the CI runner (unlike cairosvg). The
    # website keeps the vector SVG; generate_rss.py swaps in the PNG for email.
    # Non-fatal: if Chrome is unavailable, the email falls back to a "view
    # online" link (handled in generate_rss.py).
    run_soft(f'python3 scripts/generate_figures.py "published/{filename}"',
             f"Chart figures for {filename}")
    if deeper_published:
        run_soft(f'python3 scripts/generate_figures.py "published/{deeper_filename}"',
                 f"Chart figures for {deeper_filename}")

    # Step 8.7: Refresh share section + Open Graph meta tags on the just-moved file.
    # Idempotent: replaces any existing share block with the current canonical version.
    # Source of truth lives in scripts/inject_share.py.
    try:
        from inject_share import inject_into
        share_path = os.path.join(PUBLISHED_DIR, filename)
        changed, msg = inject_into(share_path)
        print(f"Share section: {msg} ({filename})")
        if deeper_published:
            deeper_share_path = os.path.join(PUBLISHED_DIR, deeper_filename)
            inject_into(deeper_share_path)
            print(f"Share section: refreshed ({deeper_filename})")
    except Exception as e:
        print(f"⚠ share-section refresh failed: {e}", file=sys.stderr)
        # non-fatal — the issue still publishes with whatever share section
        # was already in the queued file

    # Step 9: Update QUEUE_ORDER.txt
    remove_from_queue_order(filename)
    print("Updated QUEUE_ORDER.txt")

    # Step 10: Update CLAUDE.md
    update_claude_md(issue_num, filename, headline_plain, today)
    print("Updated CLAUDE.md")

    # Step 10.5: Refresh RSS feed for Buttondown subscribers
    # feed.xml drives the Buttondown email send — a silent failure here means
    # subscribers simply never receive the issue.
    run_soft("python3 scripts/generate_rss.py", "RSS feed refresh", expect_file="feed.xml")
    # The feed promise (scripts/check_feed.py): every item already sent keeps its
    # GUID, link, pubDate and title. If the rebuild broke that, put the old feed
    # back: a missed email for today costs less than re-mailing the archive.
    if not run_soft("python3 scripts/check_feed.py", "Feed promise (sent items unchanged)"):
        run("git checkout HEAD -- feed.xml", check=False)
        print("feed.xml restored from HEAD; today's issue is live on the site but not in the feed")

    # Step 11: Commit and push
    deeper_arg = f' "published/{deeper_filename}"' if deeper_published else ""
    og_card_path = f'assets/og/{filename.replace(".html", ".png")}'
    og_arg = f' "{og_card_path}"' if os.path.isfile(os.path.join(REPO, og_card_path)) else ""
    fig_arg = ' assets/figures' if os.path.isdir(os.path.join(REPO, "assets", "figures")) else ""
    run(f'git add index.html "published/{filename}"{deeper_arg}{og_arg}{fig_arg} QUEUE_ORDER.txt CLAUDE.md feed.xml')
    commit_msg = f"Publish Issue #{issue_num}: {headline_plain[:60]}"
    run(f'git commit -m "{commit_msg}"')
    safe_push(today)

    print()
    print(f"Published Issue #{issue_num}: {headline_plain[:60]}")
    print(f"Live at: https://thesportspage.net/published/{filename}")
    print("Done.")

    # The issue is published and pushed. If any non-fatal step failed, fail the
    # JOB now so the failure email actually fires — a green run must mean the
    # whole pipeline worked, not just the part that blocks publishing.
    if SOFT_FAILURES:
        print()
        print(f"{len(SOFT_FAILURES)} non-fatal step(s) failed — the issue published, "
              f"but these need attention:", file=sys.stderr)
        for f in SOFT_FAILURES:
            print(f"  - {f}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
