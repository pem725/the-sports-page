# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

**The Sports Page** — a daily sports statistics newsletter at https://thesportspage.net/. Each issue takes one strange, extreme, or counterintuitive stat and explains what it actually means. Goal: 223 issues remaining of 500

## Repository Structure

```
index.html              <- Homepage with issue archive (GitHub Pages serves this)
publish.sh              <- One-command publish script
setup-machine.sh        <- Cross-platform setup for new machines
assets/                 <- Logo, banner, favicon, QR code
published/              <- LIVE issues (linked from index.html)
  001-skenes-era.html
  002-alonso-orioles.html
  ...
queue/                  <- Ready to publish (not linked from index.html)
  008-mentor-myth.html
  009-eo-transfer-freeze.html
  ...
reserve/                <- Evergreen content, no specific date
  cfb-coaching-stabilization.html
```

## Publishing Workflow (CRITICAL — follow exactly)

### Step 0 — SYNC WITH GITHUB FIRST (always, before anything else)

**STOP. Before reading anything in this repo, before counting issues, before drafting, before checking the day of week: sync the local clone with GitHub.**

```bash
cd /home/pem725/GitTemp/the-sports-page  # or wherever the repo lives on this machine
git fetch origin main
git status -sb                            # confirm not ahead/behind in unexpected ways
git pull origin main --ff-only            # fast-forward only — never silent merge
```

This is non-negotiable and applies to **every** invocation of this skill on **every** machine — drafting, publishing, queueing, Sunday Editions, even just "let me check what's in the queue." The repo is shared across machines and the GitHub Actions autopublish bot pushes commits Monday–Saturday at 4:30am ET. Your local clone is *probably* stale, even if you worked here yesterday.

**Why this rule exists**: On 2026-05-10, a Sunday Edition was drafted from a stale local clone that was missing four autopublish commits (Issues #39–42). The recap claimed a "four-day publishing pipeline silence" that had not occurred. The bad Sunday Edition was caught only because `git push` was rejected with a non-fast-forward error. The right fix is upstream: never start work from a stale clone.

**If `git pull --ff-only` fails** (because you have uncommitted local work, or local commits that diverge): stop and reconcile *before* doing anything else. Do not force-pull, do not stash blindly. Inspect with `git log HEAD..origin/main` and `git status` first, then decide.

**If you are not in the repo directory**: find it. The skill directory and the repo are the same physical location on the machine that owns the repo (typically via a symlink). On a fresh machine, see `setup-machine.sh`.

### Step 1 — CHECK THE DAY OF WEEK (after the GitHub sync)

**Before touching the queue, before picking any file, before making any decisions: check what day it is today.**

- **If today is SUNDAY**: Jump immediately to the **Sunday Edition Workflow** below. Do NOT pick from `queue/`. Do NOT publish any regular article today. Sundays are permanently reserved for the Sunday Edition. This is not negotiable. If the Sunday Edition cannot be built for any reason (template missing, data fetch failed), stop and alert the human — do NOT publish a non-Sunday piece on a Sunday as a fallback.

- **If today is MONDAY–SATURDAY**: proceed to the Regular Publishing Workflow below.

### Regular Publishing Workflow (Monday–Saturday only)

1. **Read the publish order** from `QUEUE_ORDER.txt` in the repo root. This file lists queue filenames, one per line, in the order they should be published. Take the FIRST line that matches a file still in `queue/`. If QUEUE_ORDER.txt is empty or missing, fall back to picking the most timely non-CFB/non-repeat piece from `queue/`. **Skip any file whose name starts with `sunday-`**.

2. **Derive current state from git** (do NOT rely on the "Current State" section at the bottom of this file — it may be stale):
   ```bash
   # Count published issues (the reader-facing number for the next issue)
   grep -c 'class="issue-num"' index.html
   # See what published most recently (for the variety rule)
   git log --oneline -1
   ```
   The next reader issue number = the count from grep + 1.

3. **Variety check**: Compare today's piece against what `git log --oneline -1` shows. If it's the same topic/sport as yesterday, skip it and take the NEXT line from QUEUE_ORDER.txt instead. Never publish back-to-back same topic.

4. **Update the issue number inside the HTML file**: Search for "Issue No." and replace with the correct reader number. There are usually 2 occurrences (datebar and footer). Also update the `<title>` tag.

5. **Update the date**: Replace any placeholder or old date with today's date.

7. **Cross-reference check**: Grep the file for "Issue #", "Issue No.", and "See Issue" — verify every reference points to an ALREADY PUBLISHED issue. If referencing an unpublished piece, change to "coming soon."

7. **Add the entry to index.html**: Insert a new `<div class="issue">` block at the TOP of `<div class="issues">`, BEFORE all existing issues. Follow the exact HTML pattern of existing entries. Include: issue-num, issue-date, issue-hed (with link to `published/FILENAME`), issue-deck, and issue-tags.

9. **Move the file**: `git mv queue/FILENAME.html published/FILENAME.html`

9. **Remove the published file from QUEUE_ORDER.txt**: Delete the line you just published so the next run picks the next file. This keeps the queue order accurate.

10. **Update the Current State section** at the bottom of this file. Update ALL fields atomically — do not update the count without also updating "Last published." The fields are:
    - Published count
    - Queue contents (list remaining files)
    - Goal (500 minus published count)
    - Last published (issue number, title, filename, today's date)

11. **Commit and push**:
    ```
    git add index.html published/FILENAME.html QUEUE_ORDER.txt CLAUDE.md
    git commit -m "Publish Issue #N: brief description"
    git push origin main
    ```

12. **If ANY step fails**: Do NOT silently exit. Create a GitHub issue on this repo with the label `publish-failure` describing what went wrong, what step failed, and the error message. Use: `gh issue create --title "Publish failure: [date]" --label "publish-failure" --body "[error details]"`. Then exit. Never publish a broken or incomplete issue.

### Autopublish (GitHub Actions — Mon-Sat)

**Known problem: GitHub's cron is unreliable, and it is not our bug.** From
2026-08-27 the scheduled runs began firing **11–12½ hours late**, with one slot
dropped entirely on 08-28. Issues #152 and #153 went out at ~1:52pm and ~2:57pm
ET instead of before dawn.

Ruled out, with evidence, so nobody re-diagnoses this:
- **Not our config** — the workflow file had not changed since 2026-08-08.
- **Not Actions volume** — 08-21 had 69 workflow runs and 22 commits and
  published 54 minutes late; 08-28 had 5 runs and 1 commit and published 12h26m
  late. The relationship runs backwards.
- **Not the script** — every run that fired succeeded, and the double-publish
  guard held when four delayed runs landed together.

It matches [community discussion #201738](https://github.com/orgs/community/discussions/201738)
("delayed 8-14 hours, one day dropped entirely") and follows two GitHub Actions
incidents declared on 2026-08-26.

**Mitigations applied 2026-08-28:** crons moved off the congested `:00`/`:30`
minutes to odd ones, a fifth slot added, and a *Report scheduling lateness* step
added that prints the firing slot against the wall clock and raises a workflow
warning past two hours. Editing the workflow file also re-registers the schedule,
which is GitHub's own advice for a stuck one.

**If it persists, cron is not fixable from inside the repo.** The reliable
answer is an external nudge — `gh workflow run autopublish.yml -R pem725/the-sports-page`
from a machine that is actually awake — because a `workflow_dispatch` fires
immediately while a `schedule` does not.

**The nudge is the editor's call, never routine.** On 2026-11-28 a dispatch at 5:51am
published #243 before the editor had read it; a late cron is his review window. Ask first.
The same morning a human push landed mid-run and the bot's push was rejected three times:
`push_with_retry` now rebases onto origin on a non-fast-forward and retries, and fails
loudly only if the rebase conflicts.

**Our own trigger, from 2026-12-03 (the editor approved it; the overhaul plan is
`tracking/tqm-overhaul.md`).** `scripts/publish_trigger.py --fire` runs from cron on the
Omen at **4:31** and on the AI box at **4:41** (a no-op if the Omen got there). It never
fires before 4:30 ET or on Sunday, while a run is going, or once today's issue is live.
`--report` puts a desktop notice on the Omen at 5:05 and 7:00; at 7:00 `--alarm` also
opens a `publish-failure` issue if nothing is live. The AI box keeps a standalone copy at
`~/bin/publish_trigger.py` (re-copy it with scp after editing) and dispatches with
`GITHUB_DISPATCH_TOKEN` (fine-grained, this repo's Actions only). This is the standing
nudge; an ad-hoc dispatch at any other time is still the editor's call. Same day it was
built, GitHub's 6:29 slot fired at 7:36.

**The feed promise is a check.** `scripts/check_feed.py` fails if any item already sent
changed its GUID, link, pubDate or title; the publisher restores the old feed rather than
ship one that fails, and `feed-guard.yml` checks every push that touches feed.xml. A
deliberate headline change on a live issue: `check_feed.py --allow GUID`, and say why in
the commit.

**Reader-facing impact:** Buttondown polls the RSS feed, so a late publish is a
late *email*. That is the part subscribers notice.



A GitHub Actions workflow (`.github/workflows/autopublish.yml`) runs at 4:30am ET Monday–Saturday. It calls `scripts/autopublish.py` which handles the full Regular Publishing Workflow deterministically. **Sunday Editions are automatic too, from 2026-12-27** — `.github/workflows/sunday.yml` runs `scripts/sunday_auto.py --publish`; see the Sunday Edition Workflow below.

**Every issue carries a "What to Watch" block.** `scripts/daily_watch.py` runs
*before* the publish and writes `data/daily-watch.html`; `autopublish.py` swaps it
in for the `<!-- WATCH_BLOCK -->` marker that every queue file now carries.

**There is a quality bar, and enforcing it is the point.** A league whose best
game is below it is dropped and named in one quiet line instead: baseball under
**4 points** of swing, college past **80/20**. A section that prints something
every day regardless of whether it matters teaches the reader to skip it, which
costs more than an empty day. When nothing clears the bar the block says so —
that is real information.

**The block ranks games by measured importance, not by vibe.** For each game on
the card it reports *championship leverage*: how much playoff probability changes
hands depending on who wins. One simulation of the remaining season is run, then
each game's outcome splits those seasons in two and the gap is the swing.
Conditioning inside a single run is exact — games are independent given team
strength — and about 30x cheaper than re-simulating each game twice. Verified
2026-08-29: conditional gave +7.0/-7.9 for Mariners-Blue Jays, brute force gave
+7.1/-7.6.

The result is reliably counterintuitive, which is the point: **the biggest game is
rarely the one with the best teams.** It is the one where both clubs sit nearest a
coin flip, because that is where a single win moves the most probability.

**Fail-safe by design.** Generation is `continue-on-error`, and if the block is
missing the publisher deletes the marker and ships the issue without it. A
leverage table is never worth blocking an issue. Injection keys on an explicit
marker rather than inferring a position from the markup — a regex aimed at a
`<div>` destroyed two figures in this repo once already.

New queue files must include `<!-- WATCH_BLOCK -->` immediately before
`<div class="footer">`, plus the `.watch` styles in the `<style>` block. The
template has both. Preview any day's block with
`python3 scripts/daily_watch.py --print`.

**about.html refreshes too, and the board carries both sports.** The same
workflow step runs three refreshers before committing: refresh_about.py rewrites
the live figures fenced between the ABOUT_STATE markers, build_cfb_odds.py
reprojects the college football top 25 from SP+, and refresh_odds.py rebuilds the
board. about.html is hand-written and hand-written pages rot: on 2026-08-30 it
still cited Issues #5, #7 and #8 as recent while the archive stood at 155. Only
the numbers are generated; the prose stays hand-written.

**Regenerate OG cards with a cairosvg that parses quoted font families.** The
chart figures ask for `font-family="'Roboto Mono',monospace"`. Older cairosvg
treated that whole quoted-and-comma'd string as one family name, matched nothing,
and fell back to its default serif -- so for months all 51 chart cards showed a
different typeface than the article they linked to. It never got caught because
the failure degraded to something that looked fine; tofu boxes get noticed in a
day, a plausible serif never does. cairosvg 2.9.1 tokenises the list correctly and
the cards now match the page.

Do not settle a render disagreement by trusting the newer library. Settle it in
the browser: load the published issue and read `getComputedStyle(textNode)
.fontFamily`, because that is what readers actually see. Newer output that
differs is a hypothesis, not an answer.

**The OG card carries the topic glyph too**, composited into the top strip beside
the wordmark, because the card is where a headline is most often seen &mdash; in a
feed, or as the hero image on the emailed issue. The glyph and the wordmark are
centred *as a pair*, so adding a mark never shifts the wordmark relative to the
card.

**Two entity traps live in the card generator and both have bitten.** SVG is XML,
so only `&amp; &lt; &gt; &quot; &apos;` are predefined; everything else must be
translated or numeric. The translator missed entities whose names contain a
**digit** &mdash; `&sup2;` `&sup3;` `&frac12;` `&there4;` &mdash; because its
pattern was `[a-zA-Z]+`. One `&sup2;` in a chart label made cairosvg reject the
whole SVG and the card fell back to its stat row. `103-payroll` shipped the wrong
hero image for weeks and nobody noticed, **because the fallback looks fine**. A
bare `&` (Texas A&amp;M, R&amp;D) is now escaped rather than allowed to kill the
file.

That is the same lesson as the cairosvg font bug: a rendering failure that
degrades to something plausible will not get reported. Check the hero-element
tally after regenerating &mdash; if the chart count drops, a chart stopped
rendering.

**Never put backticks inside a double-quoted shell string.** Writing a doc update
as python3 -c "..." with backticked filenames in the text made the shell try to
execute them. Use a heredoc for anything containing backticks, dollars or angle
brackets.

**The Odds Board refreshes on the same run.** `scripts/refresh_odds.py` runs
after the publish step, recomputes every club's playoff and division odds from
the live standings, and rebuilds `odds.html` via `scripts/build_odds_page.py`.
It piggybacks on this workflow on purpose: a second schedule would inherit the
same GitHub cron delays *and* race this job for the push. It is
`continue-on-error` and runs last, so a failed refresh can never stop an issue
going out — the previous board simply stays up.

Two things about it worth knowing:

- **The stored trajectory is a WEEKLY grid, and must stay one.** The page's
  smoother uses a bandwidth counted in points, not days, so mixing weekly
  points with daily ones would silently change how much time it averages over.
  The script therefore recomputes today's numbers every day but only *appends*
  a point once seven days have passed; otherwise it overwrites the most recent
  point in place. Current numbers are always live; the curve stays evenly spaced.
- **It refuses rather than guesses.** If any club's games played plus games
  remaining does not equal 162, or a club in the file is missing from the API,
  it exits without touching the data.

It runs Monday–Saturday with the publish, so the board does not refresh on
Sundays. Manual refresh: `python3 scripts/refresh_odds.py` (add `--dry-run` to
compute and report without writing).

**PUBLISH-META requirement**: Every queue file MUST include a metadata comment block at the very top (before `<!DOCTYPE html>`). The autopublish script uses this for variety checking and index.html tag generation. Format:

```html
<!-- PUBLISH-META
topic: MLB
tags: MLB:mlb, Mets, Small Sample
-->
```

- `topic`: The primary topic/sport (used for the variety rule — no back-to-back same topic)
- `allow_clash: true` — **optional, and the only way to overrule the variety rule.**
  On 2026-09-15 the editor asked for a CFB piece to follow a CFB piece; the
  variety check inside `autopublish.py` silently skipped it and published
  something else, and nobody found out until the queue was inspected. Reordering
  QUEUE_ORDER.txt is NOT enough — the script re-checks. The flag is per-file and
  must be typed into the piece, so an override is always a recorded choice rather
  than a standing exemption, and the run log announces it.
- `sal_approved: YYYY-MM-DD` — **optional, and the only way the bot publishes Sal.**
  Added 2026-10-25 on the editor's instruction, for Sal's Peralta column on
  10-27: it had to land between two CFB pieces on a weekday morning when nobody
  could be at a keyboard. The bot publishes a Sal-bylined file only on that exact
  date; a missed day does not roll forward, the file simply goes back to being
  skipped. Only the editor sets it. Write any line about an event the night
  before in terms that stay true whatever happened (*"he took the ball for
  Game 3"*), and mark running totals as "through" the last game you saw.
- `tags`: Comma-separated, for the index.html entry. Use `Text:cssclass` to apply a color class (mlb, nfl, cfb, nhl), or plain `Text` for default styling.

**Every queue file also gets a topic glyph beside the headline**, added by
`python3 scripts/add_topic_glyph.py queue/NNN-slug.html`. Tim's suggestion,
2026-09-17: the sport was named in the kicker and the archive tags but not next to
the headline, which is the line a reader actually decides on.

Two constraints he set, both binding. It must not lengthen the headline &mdash;
the glyph carries the sport so the words do not have to. And it must be
**generic**: league shields, team marks and wordmarks are all protected, so every
glyph is a plain sporting object drawn from scratch. Nobody owns the shape of a
football.

The level problem is solved by the object rather than a label: a **college
football has two stripes and a professional one does not**, which is a real
difference between the balls and belongs to nobody. Striped ball for CFB, plain
for NFL, baseball for MLB, puck for NHL, bars for Markets, a balance for Methods.

Size them for 20 pixels and check them at 20 pixels. The first pair of footballs
drew laces as a line plus three ticks, which looked fine at 4x and merged into a
blob at display size.

**Give the `<svg>` explicit `width` and `height`, not just CSS.** An SVG with a
viewBox and no intrinsic size expands to fill its container wherever the
stylesheet is absent &mdash; and the glyph markup is copied verbatim into
`index.html` and into `feed.xml`, neither of which carried `.hed-glyph`. The
archive rendered every glyph at **642&times;494 px** against a 20-pixel design
target, and the same markup sat in the feed that Buttondown mails out. Both now
carry `width="26" height="20"`, so the glyph is correct anywhere it is pasted and
CSS only scales it where a stylesheet exists.

That is the third time a component has broken by being moved somewhere its CSS
was not: it is the same shape of fault as the OG card entity bug. **When markup
gets copied into another file, check what it depends on that did not travel with
it.** Editing `feed.xml` is safe only if GUIDs, pubDates, titles and links are
byte-identical afterwards &mdash; verify that before pushing, every time.

**When creating new queue files**, always include PUBLISH-META. Claude should add this automatically when generating new issues.

To manually trigger: go to GitHub → Actions tab → "Autopublish Daily Issue" → "Run workflow."

To dry-run locally: `python3 scripts/autopublish.py --dry-run`

### Sunday Edition Workflow (Sundays ONLY — runs every Sunday at 4:30am ET)

**IT BUILDS ITSELF. A SUNDAY IS NEVER MISSED.** Set by the editor 2026-12-27, after the
editions of 12/20 and 12/27 both went out empty (the cloud routine could not reach the score
feeds, issue #49, and nobody built one by hand): *"We can't miss any more Sundays. So the
Sunday edition needs to be an auto make."* `.github/workflows/sunday.yml` runs
`python3 scripts/sunday_auto.py --publish` at 4:43, 5:19, 6:47 and 8:23 ET (late-cron-proof;
the first success publishes, the rest exit). It carries his list, every week:

- **the week's big games**, picked by stakes x surprise (last Sunday through Saturday, NFL and
  college), each with the line as a chance and **the stat that jumped out** of its box score:
  out-gained and still won, turnovers, third downs, the leader;
- **where we were right and wrong**, graded from `data/watercooler/predictions.jsonl` (it writes
  `outcome`, `hit`, `brier`, `graded_on` back). **A forecast that is not logged there cannot be
  graded on Sunday: log every forecast a piece makes, the day it is written.** Multi-game calls
  take a rule, e.g. `"rule": {"type": "count_wins", "teams": [...], "miss_if_le": 1}`;
- **how surprised to be**: the upset arithmetic per league with 95% ranges, and its figure (so
  the OG card carries a chart);
- **today's card** by nearness to a coin flip, the week ahead's playoff games, the week's issues;
- **an apology line, automatically**, when an earlier Sunday is missing from the archive.

It is a coffee read: short generated sentences, counts not rates (grade ~4). Every score goes
through `check_scores.py`; a game whose score fails is dropped and the page rebuilt, never
printed wrong. **A hand-polished `queue/sunday-NNN.html` that passes `sunday_ready.py` is
published instead**, so the editor can still write one; the steps below describe that hand
path. Preview any Sunday without publishing:
`python3 scripts/sunday_auto.py --date YYYY-MM-DD --preview /tmp/sunday.html`.

This workflow runs instead of the Regular Workflow every Sunday.

**STEP ZERO — IF TODAY'S SUNDAY EDITION IS ALREADY PUBLISHED, STOP.** Before computing
NNN, check `git log origin/main --since=midnight --grep="Sunday Edition"` and the newest
entry in index.html. If a Sunday Edition was published today (by the editor, the evening
before or overnight), the job is done: **exit successfully without drafting, publishing or
opening an issue.** Never publish a second Sunday Edition on the same day. Added
2026-11-29: No. 034 was published by hand at 2:29am, and the 3am routine would otherwise
have computed NNN = 035, found no draft, and built a second edition from web search. It uses a copy-from-template pattern so the template itself is never modified or consumed.

**The canonical template lives at `reserve/sunday-recap-template.html` and must NEVER be modified in place.** Copy it, edit the copy, publish the copy, leave the original alone.

1. **Compute the Sunday Edition number NNN**: Count existing `published/sunday-*.html` files and add 1. First Sunday = 001, second = 002, etc. Pad with leading zeros.

2. **Copy the template to a working file**:
   ```
   cp reserve/sunday-recap-template.html queue/sunday-NNN.html
   ```
   Do NOT use `git mv` — the template must stay in reserve/.

3. **Pull fresh data with web_search** (REQUIRED before writing anything):
   - Current MLB standings and team records
   - Current NHL standings and playoff picture
   - Injury updates (especially players the newsletter has been tracking)
   - Game results from Saturday and any completed Sunday-morning games
   - Player stats for any player we've written about in the past 7 days
   - Any relevant NFL, CFB, or other sport news from the past week
   - **Never use stale data.** Every number in the final piece must come from Sunday morning's fetch.

4. **Rerun every prediction model from the past week's issues** with the fresh data. For each prediction:
   - Pull the actual current outcome
   - Rerun the relevant Bayesian model (Gamma-Poisson for ERA, Beta-Binomial for BA/FG%/win-rate) with updated data
   - Score the prediction: **HIT** (model matched outcome within a reasonable margin), **MISS** (materially wrong, explain why), **PARTIALLY HIT** (direction right, magnitude off), or **PENDING** (not enough data to judge yet)
   - Be honest about misses. Do not hide them. Misses are the point of the Sunday Edition.

5. **Fill the READER'S CONTRACT block first.** The template carries four
   slotted lines above "The Week in Review" — `{{N_ISSUES}}`, `{{N_GRADED}}`,
   `{{N_HIT}}`, `{{N_MISS}}`, `{{N_PENDING}}`, `{{N_NOFORECAST}}` and
   `{{THE_MISS}}`. They must be filled with the week's real numbers and must stay
   **above the first section**: the checker reads the first 130 words, and the
   week-in-review list alone eats that budget.

   **First read `tracking/sunday-NNN-must-include.md` if it exists.** It holds
   lines the editor has already approved for this edition (for No. 035: four
   archive corrections). They go in as written.

   `{{THE_MISS}}` is the important one. Name the week's most interesting wrong
   call plainly and say what it cost. **If the misses were dull, say so** — do not
   manufacture drama. A Sunday Edition that cannot find anything it got wrong is
   usually a Sunday Edition that did not look.

   Then run both checks before publishing:
   ```
   python3 scripts/check_readability.py queue/sunday-NNN.html
   python3 scripts/check_voice.py queue/sunday-NNN.html
   python3 scripts/check_scores.py queue/sunday-NNN.html --date YYYY-MM-DD   # Saturday's date
   ```

   **The template passes the frame check but is deliberately THIN on voice** —
   its example prose is scaffolding, not writing. A filled template scores
   `thin: you, imperative`, and that is a reminder, not a bug: the recap sections
   are yours to write, in the second person, with the imperatives. If the finished
   edition still reads thin, the sections were filled in rather than written.

6. **Replace every example value in the working file** (`queue/sunday-NNN.html`):
   - Title and masthead: set correct Sunday Edition number, date, and reader-facing issue number (count published non-sunday issues + count of published sunday issues + 1)
   - Stat cards: current issue count, predictions-hit ratio, issues remaining to 500
   - Issue list: the 5–7 issues published in the past 7 days, with correct links
   - Prediction scorecard table: one row per prediction rerun, with fresh outcomes and grades
   - "What we got right" / "What we got wrong" sections: write fresh based on this week's actual outcomes
   - Over-reactions / under-reactions: fresh honest self-assessment
   - Road ahead: preview next week's planned content from the queue
   - Footer: update Sunday Edition number and "predictions tracked from" range

6. **Cross-reference check**: Grep the working file for "Issue #", "Issue No.", and "See Issue" — verify every reference points to an ALREADY PUBLISHED issue.

8. **Inject the readership block** (auto-populated from GoatCounter):
   ```
   python3 scripts/fetch_readership.py --inject queue/sunday-NNN.html
   ```
   This replaces the `<!-- READERSHIP_BLOCK -->` marker in the template with the top-5 most-read issues of the prior week. **No token is needed at injection time.** The daily GitHub run (Mon–Sat) fetches the seven days ending yesterday and caches the block in `data/readership-block.html`; with no `$GOATCOUNTER_TOKEN` the script injects that cache, and if the cache is missing or more than 8 days old it writes a "data pending" block and still exits 0. Do not skip this step.

   Why the cache: from late August to 2026-10-17 every automated Sunday Edition printed "data pending". The cloud routine has no secrets store, so its prompt carried the token inline, and the sandbox's safety check refused every week to run a command with a credential pasted into it. Fetch where the secret lives (the `GOATCOUNTER_TOKEN` Actions secret); never paste a token into a routine prompt.

   The same daily run also freezes the college ratings on **Thursday (Friday as retry)** via `snapshot_ratings.py`. It was a manual chore and was missed for weeks 4–6, so three Sunday Editions could not show their upset arithmetic.

8. **Gate it: `python3 scripts/sunday_ready.py queue/sunday-NNN.html` must exit 0.**
   It refuses `[FILL ...]` slots, highlighted fill spans, `{{PLACEHOLDERS}}` and an
   uninjected readership marker. Added 2026-11-15: the overnight Sunday routine
   (claude.ai routine "Sunday Edition autopublisher", 3am ET) found a human draft in
   `queue/` with eight FILL slots, filled them from web search and published at 3:16am.
   It moved Notre Dame's home game to Boston College, misranked Indiana and USC, and
   cited a CFP ranking two days before its release. A correction email went out the
   same morning. **The routine now leaves an existing queue draft alone**: if it is not
   ready it opens a `publish-failure` issue instead of finishing it.

8. **Stamp the emblem** (the template is read-only, so the copy gets it):
   `python3 scripts/add_emblem.py queue/sunday-NNN.html`
   **And the topic glyph**, which the template cannot carry because it has no
   PUBLISH-META: `python3 scripts/add_topic_glyph.py --topic CFB queue/sunday-NNN.html`
   (CFB in football season; the sport of the lead otherwise). Copy the same
   `<span class="hed-glyph">` into the index.html entry. Every Sunday lacked one until 2026-11-30.
   **And its own share links**: the template's share buttons point at the template itself
   (a 404) with its example headline, and No. 034 went out that way. Run
   `python3 -c "import sys; sys.path.insert(0,'scripts'); from inject_share import inject_into; inject_into('queue/sunday-NNN.html')"`,
   then put the real `og:description` back (it falls back to the generic line).
   `sunday_ready.py` refuses a page whose share links still name the template (2026-12-06).

8. **Move the file**:
   ```
   git mv queue/sunday-NNN.html published/sunday-NNN.html
   ```

10. **Add entry to `index.html`**: Insert a new `<div class="issue">` block at the top, with the correct reader-facing issue number, link, headline, and tags (use `.tag` for "Sunday Edition").

11. **Commit and push**:
    ```
    git add index.html published/sunday-NNN.html
    git commit -m "Publish Sunday Edition No. NNN: week N recap"
    git push
    ```

### Football season changes the Sunday Edition (September&ndash;January)

From the first CFB Saturday to the Super Bowl, the Sunday Edition is **not** a
generic weekly recap. It sits between the two things readers actually care about:
Saturday just happened, and there is a full NFL card in a few hours. Set by the
editor on 2026-09-13, after No. 023 went out reading as "too AI sloppy" with a
bottom line that was "too flowery."

The shape is fixed:

1. **One line on whether we owe you a scorecard.** If nothing was forecast, say
   exactly that and move on &mdash; *"Six issues, no forecasts. Nothing hit,
   nothing missed, nothing to account for."* Do **not** spend three paragraphs
   explaining how brave it is to be graded. That was the specific failure.
2. **What yesterday's college football showed**, measured.
3. **The improbability lesson.** This is why Sunday is the right day for it, and
   it is the reason the edition exists when there is nothing to grade. The paper
   is here to teach statistics; an unlikely result is the most teachable object
   the week produces.
4. **What to watch today, and why** &mdash; the NFL card ranked by *nearness to a
   coin flip*, not by fame.

**Generate it, do not recall it.** `scripts/sunday_football.py` emits blocks 2
through 4 from live feeds and injects them at `<!-- CFB_RECAP_BLOCK -->` and
`<!-- NFL_WATCH_BLOCK -->`. This exists because No. 023 was written by hand and
carried **three wrong numbers about one baseball club, two of which contradicted
each other inside the same piece**. Numbers recalled in prose at 4am are numbers
that will be wrong.

**It grades on FROZEN ratings and refuses to do otherwise.** The week's snapshot
from `snapshot_ratings.py` is required; if it is missing the script exits rather
than falling back to today's numbers. Grading Saturday on ratings that have
already absorbed Saturday is the leakage that produced a 15-for-15 backtest.

**The upset arithmetic is the whole lesson.** Summing every underdog's win
probability gives the number of upsets a normal card should produce. Week 2:
**11.4 expected, 15 actual, across 49 rated games** &mdash; and Oklahoma State
over Oregon was 1 in 13 from the line. A long shot is startling in its own game
and near-inevitable across fifty. That is the answer to every "nobody saw this
coming" segment: somebody did, and they were wrong about which game.

**Say when we have no forecast.** We hold no NFL model yet &mdash; two weeks is
not a model. Print that plainly instead of dressing a guess as one.

**CRITICAL rules for the Sunday Edition:**
- The template at `reserve/sunday-recap-template.html` is READ-ONLY. If you find yourself editing it, STOP — you should be editing the copy in `queue/`, not the template itself.
- Sunday editions are LONGER than regular issues (~1000 words vs ~500). They earn the extra length.
- Never publish stale numbers. If the data fetch fails, stop and alert — do not fall back to the template's example values.
- The whole point of the Sunday Edition is public accountability. Misses are not embarrassing; hiding misses is.

### A Reader Asks (the question pipeline)

Reader questions are the highest-value input the newsletter has, because a real
question is *evidence of a gap*. Two of the last fifteen issues came from
readers; the goal is to raise that ratio.

The front door is `ask.html`, the "Ask The Sports Page" button in the section bar. Two channels: **`ideas@thesportspage.net`** and a GitHub issue
with the `reader-question` label.

**Use the domain address, never a personal one.** On 2026-08-24 all 23 public
`mailto:` links were moved off `pem725@gmail.com` and onto
`ideas@thesportspage.net`, matching the `license@thesportspage.net` already in
use. `feed.xml` embeds full article bodies, so it carries these links too and
must be regenerated after any such sweep — verify GUIDs, pubDates and item
titles are unchanged before pushing, or Buttondown will treat items as new and
re-send them to the list.

**Contributors send ideas the same way readers do** — straight to
`ideas@thesportspage.net`, written by hand. There is no integration and none is
wanted: the tap was never the bottleneck, having the idea is. What we DO ask for
is shape, and `tracking/contributor-pipeline.md` holds the prompt block that gets
an idea formatted with its number named, its source stated, and a NEWSINESS score
already attached. It works in Claude, ChatGPT or Codex — whatever the contributor
already has open.

It carries one non-negotiable line, and the South Carolina correction is the
worked example inside it: **an assistant may point you at a fact; it may never be
the source of one.** A contributor unsure where a number came from should write
"unknown" and let us chase it. A missing number costs an hour. A wrong one cost
us a headline.

**When a question arrives:**

1. **Log it** in `tracking/reader-questions.md` — date, first name, the question
   compressed to one line, status `new`. **Never record an email address, phone
   number, or any other contact detail** in the repo. First name and team
   allegiance is the ceiling. The message itself stays in the inbox.

2. **Vet it against the archive before writing anything.** Grep `published/` and
   `concepts/`. Most questions are already answered, and replying with a link the
   same day is a *good* outcome — mark it `answered-by-link`. Do not manufacture
   a new issue for a question the corpus already covers.

3. **Apply the three-part test** (also stated publicly on `ask.html`): is there a
   number in it or could there be; could it not be settled at the table; could a
   reasonable person be wrong about it. All three → it earns a piece.

4. **Decide the tier.** A question about a *fact* becomes an issue. A question
   about a *concept* — Gene's was — earns a concept primer as well, because the
   gap it exposes is in the curriculum, not the archive. Check
   `concepts/registry.json` for whether the concept already exists.

5. **Name the reader** in the byline or the deck, first name only, unless they
   asked not to be. Follow the existing pattern: "answering Gene", "answers Tim".
   This is a deliberate exception to the no-name-dropping rule, which is about
   family team allegiances, not readers who wrote in.

6. **Answer honestly when the data cannot.** `ask.html` promises this in public.
   A piece that says "we looked and the data will not support an answer" is a
   legitimate outcome and often a better one.

**Never** use a reader question as cover for a piece you wanted to write anyway.
The vetting step in (2) exists to stop exactly that.

### The Newsroom page (for the editorial board)

`newsroom.html`, built by `scripts/build_newsroom.py`, is the one page the board
reads: the metric, the ranked pile, the held stories, the scheduled queue, and
the open questions. **Everything on it is read from live files** — the candidate
JSON, QUEUE_ORDER, the picks ledger, index.html — so it can never be a document
someone forgot to update. Regenerate after changing candidates or the queue:

```bash
python3 scripts/build_newsroom.py
```

It is `noindex` and linked discreetly from the homepage. Not secret — the
selection process is part of what we are willing to show — but not the front
door either.

**THE HOMEPAGE IS THE ARTICLES. NOTHING SITS ABOVE THEM.** Set by the editor on
2026-09-25 (*"we're burying the news with way too much material"*), when three
cards were cut to one, and finished on 2026-10-15, when the last one went too.
The subscribe box, A Reader Asks and the Odds Board card are gone from the page;
all of them live in the section bar. Under the masthead and the bar come the
filter chips and then the latest issue &mdash; **no heading at all**, not "Archive"
and not "Articles": *"It's the sports page. Of course there are articles."* The Newsroom and the Engine are
linked from the homepage footer.

**Do not add a card or a panel back above the articles.** A new permanent feature
gets a button in the bar. The measure that matters is how far a reader scrolls
before reaching an actual story, and it is now zero.

### The board's address — thesportspage.net/board/, locked

Set 2026-10-15, after Sean could not find the board's page: *"get a URL so it's
easy for the gents... But you got to protect it also."* The budget sheet now
lives at **https://thesportspage.net/board/**, with a row of links at the top to
everything else the board reads (the Newsroom, open calls, back burner, reader
questions, picks ledger). The old `/board/k7q2-desk-9f4m/` link forwards there.

**It is encrypted, not merely unlisted.** `scripts/lock_page.py` encrypts the
generated page with `BOARD_PASSPHRASE` (openssl AES-256 with PBKDF2; the browser
decrypts it with WebCrypto), so what GitHub Pages serves is ciphertext. Each editor
types the passphrase once and the browser remembers it. The link is safe to
share; the passphrase is the thing to guard.

**It opens with the count.** Subscribers (and new this week), opens per issue,
site visits against the week before, the most-read issue, and the pace needed for
**2,000 readers by Issue #500** -- set 2026-10-17: *"by the time we hit 500 issues
... we need a few thousand readers... I need this thing to start humming."*
`scripts/readership_stats.py` fetches it at build time (Buttondown + GoatCounter
Actions secrets) and it appears only inside the locked page; the numbers are never
committed to the public repo. The Monday draft email carries the matching ask:
forward one issue to somebody who'd argue with it.

**It opens with a brief, because nobody reads a long board.** The editor,
2026-10-18: *"They're not going to read 100 pages... right up top, what do you
need? What's pressing? What's not pressing?"* Four short boxes come first, from
`data/board-brief.json`: what we need from you, pressing, not pressing, what's new.
Keep each line to a phone's width and **update the file whenever the week's asks
change** (the box shows its date and says "may be stale" after 10 days). The queue
runway is computed, not typed: when three or fewer pieces remain, or the queue is
empty, that line goes to the top in red. An empty queue no longer stops the build.
Then come the goal, the links, a compact running order, and the selection rubric
folded under a "How we pick stories" toggle.

**It refuses rather than leaks.** With no passphrase set, `build_budget.py`
writes a "being locked" page at `/board/` and keeps the old unlisted page alive,
so the board is never served in plaintext at the easy address.

**Setting or changing the passphrase** (real terminal only, see Secrets):
```bash
python3 scripts/set_secret.py BOARD_PASSPHRASE      # local
gh secret set BOARD_PASSPHRASE                       # the daily run
```
Change it to revoke someone; it is one shared passphrase. Per-person logins are
still the Cloudflare Access plan in `tracking/cloudflare-access-runbook.md`.

**Limits, stated plainly:** the repository is public, so the queue the board is
built from is readable on GitHub. The lock protects the convenient view, not the
underlying facts. Old plaintext versions stay in git history. `newsroom.html`
stays public by design and is linked from the board, not locked by it.

 — permanent features get a button, not a card

Added 2026-10-15 on the editor's ask to make the Odds Board "more permanent and
available" without adding clutter. `assets/sitenav.js` injects one slim bar
under the masthead — **Home · What to Watch · Odds Board · Pool Desk · Primers · Ask The
Sports Page · Subscribe** (About moved to the homepage footer on 2026-11-07 to make
room for the Game Watch Guide) — pinned to the top as the reader scrolls. **Subscribe is a
toggle, not a link:** it drops the Buttondown form and the scan-to-subscribe code
down from the bar on whatever page the reader is on, and a URL ending `#subscribe`
opens it on load. It is the paper's only sign-up form. It brings its own CSS (copied markup
that lost its stylesheet has broken this repo three times), shows short labels
on phones so it never scrolls sideways, and marks the current page in gold.

A page gets it with one line before `</head>`:
`<script src="assets/sitenav.js" defer></script>` (`../assets/` one level down).
`build_odds_page.py` and `build_newsroom.py` carry that line, so the daily
rebuilds keep it. Issue pages do NOT carry it; they keep their own back link.

**The bar is where a new permanent feature goes.** Only something a reader
returns to earns a button, and six is the ceiling — past that, cut something.
The editor went to seven on 2026-12-25 to add Primers; phones under 430 px get tighter
padding (never smaller type), so the row fits on one line down to 360 px.

**Links: our own pages open in the same tab; another site opens a new one.** Set by the
editor 2026-11-13, reversing the June rule that sent every link to a new tab (those tabs were
for his side-by-side comparing, not for readers, and they break the Back button). Same tab
for relative links, thesportspage.net, #anchors and mailto:; `target="_blank" rel="noopener"`
only for other domains, the share buttons and the Buttondown form. `python3
scripts/link_targets.py --check` finds violations and `--fix` rewrites them; the daily run
warns on any. The Sunday template was brought in line with the editor's approval on 2026-11-13.

The homepage archive also keeps loading as the reader scrolls (the "Show more"
button stays as the fallback), using the same sport chips to sort.

### `watch.html` — the Game Watch Guide

Added 2026-11-07 on the editor's ask (*"what to watch and when is it, what's the
line ... organize it according to implications ... sortable"*). Every game this
weekend with kickoff, channel, line and one line on why it matters; Saturday is
college; the NFL tab is the league's whole week, Thursday through Monday (it asked for Sunday
only until 2026-12-19 and dropped the Saturday games of December and the playoffs).

**It is live, not built.** The page fetches ESPN's scoreboard in the reader's
browser (the feed sends `Access-Control-Allow-Origin: *`), so lines, kickoffs and
scores are current every time it opens and refresh each minute. Nothing in the
4:30am run touches it, and it cannot go stale.

**Stakes = closeness to a coin flip x how much the two teams matter.** Closeness
from the vig-free moneyline (spread through a normal, sd 16.5 college / 13.5 NFL,
when there is no moneyline). College weight from the ranking ESPN carries, which
is the CFP ranking once the committee publishes: top 4 1.0, 5-12 0.9, 13-16 0.75,
17-25 0.5, unranked 0.15. NFL weight is `4·p·(1−p)` of the club's playoff chance
on the Odds Board (`data/nfl-odds.json`). The weights are judgment, stated on the
page; tune them in `cfbWeight()` / `nflWeight()`.

**The fan chooser** (editor, 2026-11-18: *"if it's the off season... branch off... or do you have no idea? Surprise
me. Make it fun"*). A row of sports above the tabs (Baseball, College football, Pro football, Hockey, Surprise me);
the choice is kept in `localStorage` (`tsp-fan`) and `?fan=mlb|cfb|nfl|nhl|surprise` opens it from a link. In or out
of season is judged from ESPN's season **dates**, never its label: on 2026-11-18 the MLB feed still said "Regular
Season" a week after its calendar ended. Out of season, the fan gets the return date and the in-season sports; only
in-season leagues get a tab. **Surprise me** picks each board's best game and spins between boards, because stakes
are not on one scale across sports (hockey's is closeness alone and would win every time).

**Stakes first, no betting tenor in the notes** (editor, 2026-11-28: *"I really want to know
what's at stake. Bragging rights, recruiting, whatever. Less gambling, please."*). Generated
notes lead with the rivalry and its trophy (`assets/rivalries.js`, shared with game.html so the
two pages cannot disagree; hand-kept, real
trophy names only), then a bye or cut-line spot, then a pro team's playoff chance, and only
then the chance, said as a count ("about 64 times in 100"). No over/under, no "market",
no "bookmaker's cut". The line stays. Game cards (game.html) match: an **At stake** line
opens the bottom-line banner before and during the game, and the chance is "the crowd's". Recruiting has no measure yet, so it is not claimed.

**Notes.** `data/watch-notes.json`, keyed by ESPN event id, holds hand-written
lines; every fact in one must trace to a named source. Games without a note get a
generated sentence from the line and the rankings.

### `game.html` — the game card behind every game on What to Watch

Added 2026-11-10 on the editor's ask, after the Bills-Vikings post-mortem: every
game in `watch.html` links to `game.html?lg=nfl|cfb&id=ESPN_EVENT_ID`. Live from
ESPN's summary feed in the reader's browser, like the watch page. It shows the
market's chance beside ESPN's model, **where the uncertainty is** (at most three
keys, from `keys()`: a season leader hurt or questionable, market vs model 10+
points apart, a five-game streak, a coin flip), the **halftime check**, season or
game stats, leaders and the injury report.

**The card's shape is fixed: bottom line, then three points, then a closed drawer.**
Set by the editor 2026-11-11 (*"think like USA Today ... only 3 points"*, after Koegel's
*The Exceptional Presenter*). The dark banner states the bottom line: one big number
(the favorite's chance pregame, the score live, the final after), one sentence, and a
split bar. Then **no more than three points**, each built the same way: a figure (big
number, a 100-square icon array, or two bars), a one-line headline, *Why it matters*,
and *If you miss it*. Uncertainty keys come first, the checkpoint always appears, and a
"biggest gap" point fills an empty slot pregame only when two teams differ by 15%+ on
a stat. An even game gets fewer points, never padding. Rates are said as counts ("29 of
every 100 power plays"), never as a gap between two rates. Stats, leaders, injuries,
goalies and links live in the "details" drawer, which a live refresh keeps open.

**It enforces the post-mortem's five rules in code.** Keys aim at uncertainty, never
more than three. The halftime check prints its hit rate on THIS season from
`data/halftime-baselines.json`, rebuilt daily by `scripts/halftime_baselines.py`
(nflverse for the NFL; ESPN line scores for college). Yards per play is offered
as a tiebreaker for the NFL only: college has no play-by-play we trust for it,
so no untested rate is printed. ESPN's college feed carries no injury report, and
the card says so rather than implying nobody is hurt.

A hand-written program for a game is listed in `data/programs.json` by event id;
both pages then link to it.

**Hockey got its card on 2026-11-11** (`lg=nhl`), after its checkpoint was measured:
the score **after two periods**, from ESPN line scores for every regular-season game
(292 through Nov 10: leader wins 88%, one goal 77%, two or more 94%; overtime and
shootout wins count as wins). The season opened **Sept 29** in ESPN's feed -- a scan
starting in October silently drops a week, so `nhl()` starts at Sept 15; check the
count against the standings (games played / 2). Hockey cards add **In net**: the
probable starter (from the scoreboard's `probables`, since the summary lacks them),
season save percentage, and any of the club's goalies on IR; a key fires when the
starter is not the club's games-played leader. ESPN has no hockey win model and the
puck line is always 1.5, so the market's moneyline stands alone and there is no
spread fallback. On What to Watch, hockey is the **Tonight · NHL** tab; with no NHL
playoff model yet, its stakes number is closeness alone, and the page states the
night's range of favorites instead of stamping "coin flip" on every game.

**Yards per play, adjusted for the schedule, on every football card and program** (editor,
2026-11-12: *"yards against a top-notch defense count way more than yards against a patsy"*).
`scripts/ypp_ratings.py` runs daily and writes `data/ypp-ratings.json`: each team-game is one
row, ypp = average + offense + opponent's defense + home edge, fit by play-weighted least squares
with one game's worth of ridge shrinkage. College from CFBD box scores (plays = rushes + passes;
college counts sacks as runs), cached in `data/ypp-cfb-games.json` so a day costs about 3 calls;
NFL from nflverse. Keys are ESPN team ids, which CFBD shares. Cross-checked 2026-11-12: all 18
Indiana team-games match ESPN to the yard but one.

**It prints its own test, because it is a rate.** Walking forward week by week, the adjusted net
picked 232 of 357 college winners (points, same model: 227) and 61 of 92 NFL winners (points: 61).
It is about as good as points, not better, and it is partly different information (they correlate
about .75). Say that; do not oversell it. On the card it fills a pregame slot before the generic
"biggest gap" point, and its table sits at the top of the details drawer.

Basketball needs a measured checkpoint (the score after three quarters is the
obvious candidate) before it gets a card.

### `where-it-stands.html` — any hitter's or pitcher's season since 1901, on 0 to 100

Added 2026-11-13 on the editor's idea: put every number on a relative continuum. Each stat
gets its percentile **within its own season** (leads: it holds the rules, parks and strategy
fixed), then its percentile **all time** on a second line, then a line on how big that
league ran. Percent of maximum was tried and dropped: one record (Wilson's 191 RBI) sets the
ceiling for everyone. 100 is reserved for the single top value; everyone else caps at 99,
because rounding printed 100 for a 99.7. Population: 300+ PA, scaled for short seasons.

**Pitchers (added the same day)** are ranked only within their job: starters (half their games
started, 100+ innings) against starters, relievers (40+ innings) against relievers. Every
percentile runs in the direction of its sentence ("had a better ERA than 90 of every 100").
Saves rank relievers only, from 1969. Before the 1950s the reliever group is mostly swingmen,
and the page says so.

**Players are keyed by MLB id, never by name.** Two Pedro Martinezes (one spelled with an
accent, one without) were merged on the first build, and Pedro of the Red Sox showed a 1994
Padres reliever's line. Shared names, compared without accents, carry their span of seasons.

**NFL (added the same day)**, 1999–2025 from nflverse, by `scripts/build_stands_nfl.py` →
`data/stands-nfl.json`: ranked within position (QB, RB, WR, TE, DL, LB, DB, K), regulars per
16 games scaled to 17. Defenders need only 10 games because the feed has no snap counts, and
the page says so. Kickers live in nflverse's "SPEC" group and are taken by position. 100 goes
only to a top value nobody else matched: ten kickers at 100% on extra points are not each
"the best". Rebuild after each Super Bowl.

Data: `python3 scripts/build_stands.py` → `data/stands-mlb-hitting.json` and
`data/stands-mlb-pitching.json` (about 4 MB each, 1 MB gzipped). Rebuild each winter after the
World Series. It shares its season cache with the constructs research in
`research/constructs/baseball-hitting/`, where the calibration and factor-analysis work lives.

### `concepts/index.html` — the primer shelf, built from the archive

Added 2026-12-25 on the editor's ask (*"Where's the primer section?"*, then *"an auto index so
that readers who are interested in different models ... get a real example"*). Until then the
29 primers were reachable only through (i) links inside issues. `scripts/build_concepts_index.py`
groups them by theme from `concepts/registry.json`, takes each one's first deck sentence, and
lists **every published issue that links to it**, scanned from `published/` with the reader
number and headline from `index.html`. The daily run rebuilds it, so a new issue with an (i)
link joins its primer's list the morning it publishes. The homepage footer and every primer
link to it. A new primer needs only its registry entry; a theme with no shelf name fails the
build rather than vanishing.

### `engine.html` — the guts, opened up

The public account of how this paper is built: architecture, the daily run, the
NEWSINESS metric, the seven checks with each one's stated limit, and **an
unvarnished list of everything that broke**. Written 2026-09-25 on the editor's
instruction to open the engine so other people can take it.

Two things about it that matter.

**Every figure on it was measured, and it says so with a date.** 180 issues in
181 days, 6.96 a week, 75 scripts, 15,718 lines. Those go stale. When they are
refreshed, re-measure rather than edit — the commands are the ones in this file —
and move the date line in the footer.

**The failure log is the point, not the architecture.** Anybody can publish a
diagram of their pipeline. The section that is actually worth something to another
newsroom is the one listing the fabricated ranking, the 15-for-15 leak, the font
that was wrong for months, and the share panel that printed twice — because every
one of those failed while still looking fine. Do not quietly drop an item from it
once it is fixed. A fixed bug that is no longer recorded is a bug that costs full
price the next time.

### `every-program.html` — every college program since 1869, as a time-lapse

Built 2026-10-27 on the editor's ask, after his friend Julian Critchlow's
[Channel-swim map](https://channel-swims.info/crossed); Julian gave his blessing
and is credited on the page. Each dot is a major program: across, all-time games
played (log scale); up, all-time winning percentage; behind them, the funnel where
a fair coin would land (.500 plus or minus 1/&radic;games). Julian's "everyone
starts at hour zero" idea is the second clock, **From season 1**.

Rebuild with `python3 scripts/build_every_program.py` (add `--fetch` once a year,
after James Howell updates his scores in January). The chart's code is
`assets/every-program.js`; the builder inlines it with the data, and computes
every number the page's text quotes, so the words cannot drift from the data.

**Two traps in the source, both stated on the page:** Howell records results *as
played* (vacated wins stay in; Alabama 999&ndash;319&ndash;42, officially
985&ndash;345&ndash;43), and he counts only *major-college seasons* (Notre Dame from
1899, Yale through 1981). Never quote a program's total from it as "the all-time
record". Checked 2026-10-27: 31,525 of 31,553 games from 2005 to 2025 match
CollegeFootballData to the exact score.

**A chart in an issue needs `class="chart"` on its `<svg>`**, or the OG card
silently falls back to the stat row. **Never put `style="width:100%"` on the chart's `<svg>`** (size it from a `.chart{width:100%;height:auto;display:block}` CSS rule instead): cairosvg reads the inline percent width as zero and the card renders as a blank panel. Issue #233 shipped that way on 2026-11-18 and was caught only by opening the PNG. Do not use `paint-order` for label halos
either: cairosvg ignores it and the labels vanish from the card. Stack a
cream-stroked copy of the text under the real one instead.

### `payroll-markets.html` — payroll against city size, every season since 1985

Built 2026-12-13 for Issue 231 (Tim's question) on the editor's ask for a year-to-year
widget. `python3 research/payroll/history.py --write` fits log payroll on log market size
for each season with a 95% bootstrap range; `python3 scripts/build_payroll_markets.py`
inlines the result and computes every number the prose quotes. Three rulers: people,
total income, income after local prices (BEA RPP, 2008 on). Inputs are committed under
`data/payroll/` by `research/payroll/build_history_inputs.py`. **The seam:** Lahman summed
salaries through 2016, the commissioner's year-end figures from 2020, 2017-19 missing; the
page says so. Rebuild each December when the AP's final payrolls land.

### The data-source library — `data/sources/registry.json`

Set 2026-12-13: the board sends any data source they stumble on and we keep it.
`python3 scripts/sources.py --add ID ...` logs it as a *candidate* (first names only, never
contact details); `--fetch ID` keeps a dated private snapshot with its SHA-256 under
`~/.local/share/sports-page/sources/`, **never in the public repo**; `--write-md`
regenerates `tracking/data-sources.md`, the readable list; `--check` validates. A source
becomes *vetted* once one of its numbers has been checked against a second source, and
*in-use* once a script reads it. Record the trap you find in every source: that field is
the point.

### NEWSINESS — the metric that picks the story

`scripts/newsiness.py`, rubric in `SKILL.md` Step 0.5, candidates in
`data/story-candidates.json`.

```
NEWSINESS = (GRIP / 10) x (0.35 TWIST + 0.25 CLOCK + 0.15 STACK + 0.25 CARRY)
```

**GRIP multiplies rather than adds, and that is the whole editorial position.**
This paper is stats driven by sports, not sports driven by stats. A Super Bowl
with a dull number scores near nothing; a Tuesday game between two eliminated
clubs with a shocking number can lead. Audience (STACK) carries the smallest
weight on purpose.

Three things to keep doing with it:

- **Score before writing.** It costs two minutes and it has already caught the
  difference between a story we wanted to be true and one the data supports.
- **Log the rejects too.** What we passed over, and why, is a future issue and
  eventually a published ranking — readers should be able to see the selection,
  not just the selected.
- **Let the panel overrule it.** Tim, Sean and Patrick jr score independently
  with `--panel`. A metric nobody can argue with is a metric nobody is using; the
  disagreements are where the rubric gets tuned.

### One slot a day — so newsworthiness and decay decide the order

There is exactly one issue per day. Every piece therefore competes with every
other piece, and two things settle the order. Neither should live in anyone's
head.

**1. How fast it rots.** Every queue file declares `decay:` in its PUBLISH-META,
directly under `topic:`:

| decay | meaning | must publish within |
|---|---|---|
| `hot` | numbers move daily | ~3 days, or rewrite it |
| `dated` | tied to a fixed event | before that event |
| `slow` | season-bound, stable for weeks | ~3 weeks |
| `keeps` | methods or history | any time |

**2. Whether the rotation holds.** No two consecutive issues share a topic.

Check both with **`python3 scripts/queue_health.py`**, which walks the real
calendar and flags a clash, a piece that will be stale by its slot, or a thin
buffer. Run it after any reorder — reordering by list index has already produced
three back-to-back clashes in one go, because eyeballing a list is not the same
as walking the dates.

**The buffer is not padding, it is capacity.** Keep **at least two** `keeps`
pieces in the queue at all times. They are what lets a breaking story jump the
line without leaving a hole behind it. A queue of nothing but hot pieces cannot
absorb news; a queue of nothing but evergreen ones is never about anything.

**When news breaks, it wins.** A timely, stats-backed piece displaces a `keeps`
piece, never the reverse. The displaced piece goes to the back, not the bin.

**But the standard does not move.** Newsworthy is necessary, not sufficient —
every issue is still built on a number we computed and can defend, still passes
`check_readability.py` and `check_voice.py`, and still states its limits. A piece
that is timely and thin costs more than an empty day, because it is the day's
only slot.

### Content Tiers:
- **Timely**: Breaking news, injuries, game results. Publish immediately. Goes stale fast.
- **Analytical**: Trade analyses, historical comparisons, series pieces. Publish to fill gaps.
- **Evergreen**: Off-season analyses, methodology explainers. Publish anytime.

## Secrets — non-negotiable

**Never expand a secret in a shell command. Ever.** Not to check it, not to
confirm it exists, not "just this once."

This rule exists because the same mistake leaked a live token into a chat
transcript **twice in one week**, both times from a check that looked safe:

```bash
echo "TOKEN: ${TOKEN:+SET}${TOKEN:-unset}"     # LEAKS THE VALUE
```

`${VAR:-default}` substitutes the **value** when the variable is set. The
`${VAR:+SET}` half is harmless; the `:-` half prints the secret, and the pair
reads as a safe presence check. Being careful is not the fix — careful failed
twice.

**Where secrets live:** `~/.config/secrets/tokens.env`, mode 600, in a 700
directory, sourced from `~/.zshrc`. Not in `~/.zshrc` itself, not in the repo,
not in any file git can see. Reference them by name only: `$CFBD_KEY`.

**Setting one requires a real terminal.** `set_secret.py` now refuses to run
without a TTY. This is not fussiness: `getpass` silently falls back to a mode
that ECHOES the input (`Warning: Password input may be echoed`), so running it
through an agent, a pipe, or Claude Code's `!` prefix would print the live
secret into the transcript. Discovered 2026-08-24 attempting to store the
Porkbun keys; nothing leaked only because stdin happened to be empty.

```bash
# in a real terminal window:
python3 scripts/set_secret.py PORKBUN_API_KEY

# or, if the value is already in a file (file is shredded afterwards):
python3 scripts/set_secret.py PORKBUN_API_KEY --from-file /path/to/keyfile
```

**To check one, use the tool, which has no code path that can print a value:**
```bash
python3 scripts/check_env.py                # all of them
python3 scripts/check_env.py CFBD_KEY       # one
```
It reports SET/unset, length, and a salted SHA-256 fingerprint. The fingerprint
is stable, so it confirms a rotation actually changed the token while revealing
nothing about it.

**Banned outright:**
```bash
echo $TOKEN            env | grep TOKEN         printenv TOKEN
echo "${TOKEN:-x}"     set | grep TOKEN         curl -v -H "Authorization: $TOKEN"
```
Passing a secret to `curl -H` is fine. Adding `-v` or `--trace` to that same
command is not — it echoes the header.

**Porkbun** (the registrar) issues a *pair*: `PORKBUN_API_KEY` and
`PORKBUN_SECRET_KEY`. Both are stored the same way as everything else and are
used together. Talk to it via `scripts/porkbun.py`, which passes them as
`X-API-Key` / `X-Secret-API-Key` headers straight from `os.environ` and has no
code path that prints either one:
```bash
python3 scripts/porkbun.py --ping                    # do the keys work?
python3 scripts/porkbun.py --mx thesportspage.net    # is mail routable?
```
Two things worth knowing before reaching for it. **Email forwarding is not in
the v3 API** — of 68 endpoints the only `/email` one is `setPassword`, for the
paid mailbox product, and `addUrlForward` is *web* redirects. Forwarding is
dashboard-only. And **API access must be enabled per-domain** in the Porkbun
control panel, so a valid key pair can still return an error for a domain.

**CFBD_KEY belongs to the paper, not to a person.** From 2026-09-10 there are two
CollegeFootballData keys and they must not be confused. The pipeline's key is
issued to the paper's own address and lives in `tokens.env` and in the GitHub
Actions secret of the same name; both were set that day and fingerprint alike.
Patrick's original key is now **personal research only** and must never be put
back into this repo or its CI.

Two reasons the split is worth keeping. CFBD rate-limits **per key**, so research
pulls can no longer eat the quota the 4:30am autopublish run depends on. And the
older key was exposed in a transcript, so it is not private even though it still
works.

Rotating here means asking CFBD to invalidate a key. Requesting one from a second
address only *issues* a second key &mdash; the first stays live. Use the word
"reissued" for that, and confirm any swap with
`python3 scripts/check_env.py CFBD_KEY`, comparing the fingerprint against the
value in `tokens.env` rather than the running shell: the Bash tool spawns bash,
never reads `~/.zshrc`, and so keeps whatever it inherited at launch. A stale
shell looks exactly like a failed rotation.

**For CI**, use `gh secret set NAME` and paste at the prompt, or
`gh secret set NAME < file`. Both read the value without echoing it. Never put a
token in a workflow file.

**If a secret is ever exposed, rotating it is the only remedy.** Moving it
somewhere safer afterwards does nothing for the value that already leaked.

**This is an American newspaper. Use American spelling.** Checked by
`python3 scripts/check_spelling.py --all`. The rule exists because a sweep on
2026-09-23 found 102 British spellings across 46 files, 52 of them already
published &mdash; *favourite, analyse, grey, defence, centred, cancelled*. Each one
is invisible on its own, which is exactly why nobody caught them.

## The AI box — a local reader, never a source

From 2026-10-25 the house AI box (Framework Desktop, 128 GB; Ollama at
`http://192.168.0.65:11434`, models gpt-oss:20b, gemma3:27b; details in
`~/GitTemp/NASerator/docs/ai-box.md`) does desk work for the paper. **It is
LAN-only: the GitHub Actions publish cannot reach it, so nothing in the 4:30am run
may depend on it.** No auth on it, never port-forwarded.

**`python3 scripts/cold_read.py queue/NNN-slug.html`** is the first job: the model
reads the piece once, as a stranger, and reports the question, the answer with its
number, what it expected, and where it got lost. It closes the gap
`check_readability.py` admits to (presence, not quality). Run it before queueing
and compare its answer to what the piece meant. First run caught a Sal sentence
built on a statistic about a statistic ("batted .31 when they put the ball in
play"), rewritten as a count.

**The box's desk jobs (all LAN-only, all advisory, none commit or publish):**

| tool | role |
|---|---|
| `scripts/aibox_desk.py` | the morning desk, cron 05:50 on the workstation: fast-forward pull, `queue_health.py`, cold-read new or changed scheduled pieces, water-cooler collection; report at `~/.local/share/sports-page/desk-report.md` and a desktop notice when the runway is two issues or less. **Read the report at the start of a session.** |
| `scripts/cold_read.py` | a stranger reads one piece: question, answer, number, where it got lost. `--out` for archive sweeps (first sweep: `tracking/coldread-archive-2026-10-25.md`) |
| `scripts/archive_match.py` | "does the archive already answer this reader question?" shortlist; open every page before replying |
| `scripts/headline_variants.py` | brainstorm only: 20 headlines filtered by `check_headline.py`, numbers not in the piece dropped. First trial wrote weaker headlines than ours and overclaimed one; the editor picks |
| `scripts/water_cooler.py` | the numbers the press leans on, one article at a time; plan in `tracking/water-cooler-numbers.md` |

Further roles that fit, not yet built: vision checks of OG cards with gemma3 (the "fallback looks
fine" failures above are exactly what a second pair of eyes catches), alt text for every figure,
and reader-mail triage that keeps the inbox in the house.

**The model is a reader, never a source.** Nothing it says enters a piece as a
fact -- the same rule as web-search summarizers, for the same reason. The family
privacy rule also applies: anything private goes to the box or nowhere, secrets to
no model at all.

## No number without a receipt; no method without a known answer

Set by the editor 2026-11-30, after four published estimates (Issues #1, #24,
#26, #32) turned out wrong for one shared reason: the printed number was never
re-run against the code that produced it. *"If we don't have a built-in mechanism
for doing simulations as well as validations of any estimate... we're severely off."*

- **`scripts/estimators.py`** holds the paper's models (season projection with
  banked wins, Gamma-Poisson rates, stabilization, phi with the right test).
  A piece that estimates something calls these, not a fresh one-off.
- **`scripts/known_answer.py`** plants a truth in simulated data and requires every
  estimator to find it and to give 90% ranges that hold it ~90% of the time. It
  also runs each old mistake and requires the test to catch it. Runs daily; a
  failure opens a `publish-failure` issue. Add a test with every new estimator.
- **`scripts/check_receipts.py`**: mark estimates `<span data-claim="name">76</span>`,
  name the script in PUBLISH-META (`receipt: scripts/receipts/NNN-slug.py`, which
  prints one JSON object), and the publisher re-runs it before publishing; a
  mismatch at the printed precision holds the piece like a wrong score.
  `--survey queue/*.html` lists pieces that read like estimates but carry no receipt.
  **Limit:** it checks the number, not the sentence ("34% never" vs "34% do").
- **Rounded on purpose? Say so:** `<span data-claim="n_80" data-round="100">900</span>`
  passes for 897.8. Without `data-round`, "900" must be 899.5&ndash;900.5.
- **Every piece in QUEUE_ORDER has a receipt as of 2026-11-30** (214&ndash;222). Wiring them
  caught five real slips: a run average that counted QB scrambles (4.5, designed runs
  4.3), a rounding drift (230, really 224), bootstrap intervals printed under a
  "Fisher's z" label (217, 220), and arithmetic that said 26 + 3 = 30 (216). Rule of
  thumb: **an interval must be the one its methods line names.**
- Receipts read only committed data. Where data must stay private (Baseball Savant), the
  receipt re-runs the analysis when the files are present and otherwise reads the
  committed aggregates that analysis writes (`scripts/receipts/_baseball_repeats.py`).
  Shared helpers start with `_`; `build_script_index.py --check` fails on a receipt no
  piece (or `tracking/` draft) names.

## Every script has a job

`scripts/INDEX.md` lists every script and its role (daily run, library, tool,
receipt for a published piece, story bank), generated by
`python3 scripts/build_script_index.py`. Run `--check` after adding a script: it
fails on anything that does not compile or that nothing explains. Set by the
editor 2026-11-30 (*"I want all of the parts that are here not to be strays, but
to be functional"*), after a builder that had not compiled since May turned out
to have silently never produced its five pages. Finished one-time jobs go to
`scripts/retired/`, never back into `scripts/`.

## The work queue

**`TASKS.md` is the open list.** It states, for each task, the question, the data
source, what done looks like, and the trap already discovered in it. Read the trap
before starting. If a better question turns up while working on one, write it down
there rather than quietly substituting it.

## Editorial Rules

- **NEVER GRADE A FORECAST ON A SOURCE YOU CANNOT CONFIRM FROM A PRIMARY FEED.**
  Added 2026-09-08 after Sunday Edition No. 022 led with a fabricated ranking.
  It claimed South Carolina had "gone from unranked to No. 10 in the AP poll."
  No such poll existed: week one ran through Labor Day, so the first in-season
  AP poll did not appear until the Tuesday. When it did, South Carolina was not
  in it. That issue went to the list.

  **The mechanism is worth understanding, because it will happen again.** The
  edition was assembled at 4:17am and asked a web search what the new poll said.
  **A search summariser will answer that question whether or not the poll
  exists**, reconstructing a plausible ranking out of a previous season. Every
  surrounding fact was true &mdash; the 57&ndash;0 score, the opponent, our own
  33rd-place ranking &mdash; which is precisely what made the single false link
  survive. A fabrication embedded in accurate context is far harder to catch
  than an invented story.

  **Three rules, all checkable:**

  1. **No poll, award, ranking or vote may be cited before its scheduled
     release.** Check the calendar first. In-season AP polls land Sunday
     afternoon, or Tuesday when week one runs through Labor Day.
  2. **Anything that grades a prediction must trace to a primary feed** &mdash;
     CFBD, MLB Stats API, nflverse, the venue itself. A web search may point you
     at a fact; it may never be the source of one.
  3. **Two independent confirmations for any number in a headline.** The Kent
     State score had them. The ranking had none.

  **Check it:** `python3 scripts/check_poll_claims.py published/sunday-NNN.html`

- **EVERY SCORE IS CHECKED AGAINST TWO FEEDS, BY A SCRIPT.** Added 2026-11-02
  after Sunday Edition No. 030 printed the Notre Dame&ndash;Navy halftime score
  two ways in one edition, both wrong (Navy "led 13&ndash;7 at halftime" and
  "trailed 13&ndash;7 at halftime"; Notre Dame led 14&ndash;13), a 7&ndash;6 first
  quarter that was 7&ndash;3, an 8&ndash;1 record that was 7&ndash;1, and an ACC
  title game Notre Dame does not play in. The first sweep of the archive then
  found two more that had gone out: Texas A&amp;M "now 1&ndash;3" (it was
  2&ndash;2, No. 025) and "Mets won 4&ndash;3 vs. Angels on May 2" (that was May 1;
  on May 2 they lost 4&ndash;3, No. 004).

  `python3 scripts/check_scores.py FILE` finds every score-shaped number, works
  out the game from the team names around it, and checks it at the right moment:
  the final, halftime, a quarter, or any score the game passed through. It checks
  **who** was ahead ("X beat Y 4&ndash;3" with X losing is wrong), the **date** if
  one is written beside it, and a record stated as current ("now 7&ndash;1").
  ESPN is the first feed; the second is CollegeFootballData, the MLB Stats API,
  nflverse or the NHL API. Two feeds disagreeing is its own failure.

  **Where it runs:** before queueing (with the other checks); in the Sunday
  Edition checks; in `autopublish.py`, where a failing piece is skipped, the next
  one publishes, and a GitHub issue names the number; and on the AI-box morning
  desk with `--aibox`, over every scheduled piece and everything published in the
  last three days. The box only *points* at claims written in words ("led by six
  at the half"); the feeds settle them, and a quote that is not in the piece word
  for word is thrown away.

  **It prefers missing a number to crying wolf**, because a checker that cries
  wolf gets switched off. Season, series, conference and projected records are
  listed as "not checkable", not judged; only a record stated as current can fail.
  First full sweep: 2 real errors flagged across the last 40 issues, no false
  ones. A correction box is skipped automatically (it quotes the wrong number on
  purpose); mark any other deliberate quote with `data-scorecheck="skip"`.
  before publishing any Sunday Edition.

- **CHECK OTHER PEOPLE'S NUMBERS THE SAME WAY: `scripts/check_column.py`.** Built
  2026-12-30 on the editor's ask (*"I need to be able to flag these things right away
  ... check every number"*), after a hand check of a Notre Dame-Iowa column and its
  comments. Paste the column into a file OUTSIDE the repo and run
  `python3 scripts/check_column.py FILE --league cfb|nfl`. It runs every score and
  record through `check_scores.verify` across the whole season, and checks team
  counts, per-game rates and national ranks ("34 sacks", "No. 3 in fewest turnovers
  lost", "led the nation in sacks with 51"): college against CFBD box scores AND ESPN
  team stats, the NFL against ESPN only (marked one feed). `--json` prints the
  checks in the claims-ledger shape for the entry's `checks` field. A rank passes
  within one place (ties; total vs per game). Player lines, play-by-play, rankings at
  kickoff, bowl fields, lines and dates are not covered yet and it says so. **Limit:**
  regex extraction, so a number written in words is missed; it prefers missing a
  claim to inventing one. First run caught Tennessee's sacks, 51 by ESPN and 50 by
  CFBD: when the feeds split, it says CHECK, never OK.

- **HEADLINES OPEN THE GAP. THE DECK CLOSES IT.** Added 2026-09-01 after the
  editor's verdict that the titles were not creating enough pull. The diagnosis
  was not bad writing. Measured across the last 43 published pieces, **67% were
  the two-beat antithesis** ("X. Now Y.") against a sensible ceiling of 25%, and
  the median ran 13 words. The real fault was subtler: our headlines were
  *finished*. "Home Field Is Worth Thirteen Ranks. Most of It Is the Road Team
  Losing Them" states the finding, the mechanism and the size, so there is
  nothing left to learn and no reason to open it.

  We were obeying BLUF one step too early. The finding belongs in the first
  breath **of the piece** — the deck. The headline's job is to make the gap
  unbearable.

  **The rules, each derived from a headline the editor accepted or threw out:**

  1. **Numbers must count people or things, never statistics.** *"209 of Every
     1,000 Never Pitch Again"* landed; *"2.98 Does Not Mean Three Times
     Likelier"* was rejected on sight. 209 are men. 2.98 is a statistic about a
     statistic and means nothing to anybody.
  2. **Round in the headline, exact in the piece.** 5,755 schools became *"More
     Than Five Thousand High Schools Produced Nobody"* — his edit, and he was
     right. The rounded number is heard; the precise one is read.
  3. **Admit error in the headline whenever you have earned it.** *"We Were Wrong
     About Cleveland"* got the biggest reaction of anything tested. It is the
     strongest headline this paper owns and it cannot be faked.
  4. **Never headline the apparatus — unless you are confessing it failed.**
     Describing our rig is dull; admitting it broke is rule 3 and outranks this.
     *"Our Model Underestimated the Mets by 1.3 Wins"* is an admission, not an
     advertisement. *"We Built a Schedule Rating That Cannot
     Know Who the SEC Is"* — hated. Nobody opens a newspaper to read about the
     newspaper's method. *"The SEC Has an Edge. It Is 0.4 Points."*
  5. **A question works when a fan would actually say it out loud.** *"Where Do
     They Find These Guys?"* survived because it is speech, not a rhetorical
     setup.
  6. **Absence is louder than abundance.** *Produced nobody. Never pitch again.
     Nobody wins 102% of the time.* Reach for the zero before the count.
  7. **The unequal comparison needs no number at all.** *"One Game Told Us More
     Than the Whole Summer Did"* has no figure, no question and no absence, and
     it works because a small thing beats a large one.
  8. **Two beats, and the second must land a NEW fact** — never explain the
     first. Ten words is the target. **But a third beat that delivers a
     PUNCHLINE is exempt**, and this was learned by nearly deleting two of the
     best headlines in the archive: *"The Jets Are the NFL's Second-Worst
     Drafters in Rounds 1-3. The Worst Are the Patriots. The Patriots Won Six
     Super Bowls."* and *"One Pays $584K. The Other Pays $633K. Guess Which Is
     Which."* Length is not the fault when the beats build to something.
  9. **Cap the two-beat antithesis at one in four.** It is the same tic the body
     copy has, and once the reader hears the rhythm every headline sounds alike.
  10. **Juice only from the real number.** Never promise what the piece does not
      pay. This is the line between a good headline and the cherry-picked
      broadcast graphic we exist to slow down.

  **The punchline exemption is implemented, as of 2026-09-10.** Rule 8 had stated
  it since the day it was written and the checker had never enforced it, so both
  headlines the rule exists to protect still failed. A third beat is now exempt
  when it is **six words or fewer** and does not merely explain &mdash; and the
  word-count fail is waived with it, because length is not the fault when the
  beats build. Across the archive that exempts 18 of 169 headlines, all of them
  the intended class, and still catches the one real run-on. That is the fourth
  time a headline rule was documented but unenforced; when the checker disagrees
  with a headline you believe in, **read the checker before rewriting the
  headline.**

  **Check it:** `python3 scripts/check_headline.py queue/NNN-slug.html`, and
  `--corpus` for the tic rate across everything published.


  **What the sweep of the archive actually found, 2026-09-04.** Less than
  expected, and the tool was most of the problem. Three real bugs in
  `check_headline.py` were flagging good work: it read only `h2.hed` while 117 of
  164 issues use `h1.hed`; it counted only digits, so *"Twelve Playoff Spots.
  Five Real Title Threats."* registered as having no pull at all; and its
  apparatus rule fired on confessions. **The daily issues are largely fine.** The
  one systematic defect was the **Sunday Edition inventory title** — *"Six
  Issues, Four Open Predictions, and Five Days to the Deadline"* — which is a
  table of contents rather than a headline. Title a Sunday Edition by the week's
  best story or its most interesting miss, never by the count of issues
  published. Reference pages, methodology supplements and concept primers are
  **exempt from all of this**: a page someone looks up wants a descriptive name.

- **WRITE IN PATRICK'S TEACHING VOICE.** Added 2026-08-20. The house voice is not
  a generic "newsletter" voice; it is the voice of `GradStats-Book`. The full
  comparison lives in `corpus/house-style.md` and every target is measured, not
  asserted: 52,069 words of his teaching prose against 203,522 words of the
  newsletter.

  **The gap is person, not punctuation.** He writes *to* a reader; the newsletter
  wrote *about* sport.

  | | newsletter | his book |
  |---|---|---|
  | you / your | 5.91/1k | **15.67/1k** |
  | we / us / our | 3.34/1k | **8.44/1k** |
  | imperatives (Notice, Watch, Hold onto) | 0.23/1k | **1.20/1k** |
  | semicolons | 1.94/1k | **4.51/1k** |

  **Do NOT scrub em dashes.** The first pass measured a 200x "overuse" against the
  book and it was an artifact: he uses the dash aside *more* than the newsletter
  does (15.94 vs 12.25 per 1k), he simply types it as a spaced hyphen. Removing
  them deletes his voice and replaces it with nothing.

  **The classic AI tells are already at zero** across all 175 works: "it is worth
  noting", "underscores", "testament to", "pivotal", "delve", "tapestry". Keep
  them there, but do not go hunting for them. The real problem is a handful of
  moves repeated into invisibility — the antithesis *"X is not A. It is B."*
  appears in **78 of 175 pieces**, "exactly" 188 times. A tic is a frequency
  problem, not a banned word.

  **Moves to borrow from him:** name the misconception before correcting it;
  address the reader constantly; state what they will be able to do; **admit your
  own past error by name** ("including an old version of mine"); bold the term and
  italicise the pivot; ask a question and answer it immediately; use homely
  physical analogies; name stakes concretely; deadpan humour, never a joke for its
  own sake; say the hard part plainly ("That 20% should bother you").

  **Check it:** `python3 scripts/check_voice.py queue/NNN-slug.html`

- **THE READER'S CONTRACT — say what the piece is FOR.** Added 2026-08-17 after
  Issue #142 scored a Flesch-Kincaid grade of **5.0** and was still opaque. Simple
  words, invisible purpose. A sixth-grader could read every sentence and still not
  know why the piece existed.

  So four things must be findable in the first ~130 words, plainly labelled:

  1. **The question.** Written as an actual question, with a question mark.
     *"Why does an upset feel so much better than an ordinary win?"*
  2. **The answer, with its number.** *"A team that wins 29 of 100 over a season
     wins 48 of 100 in one sudden-death game."*
  3. **Why it is surprising.** Name what a reasonable person would have expected,
     then say how the answer differs. *"Most people assume a one-game playoff
     merely fails to protect the better team. It does something stronger."*
  4. **What the reader gets.** What they will be able to see or do afterwards.

  Then close with a **titled takeaway section** — "What to take home: …".

  **The measured baseline, so the gap is not in doubt.** Across 146 published
  issues: only **7%** had a takeaway section, only **12%** asked a question in the
  opening, only **28%** ever named an expectation contrast. The frame was not
  slipping; it was mostly absent.

  `scripts/check_readability.py` now reports a READER'S CONTRACT verdict alongside
  the grade, and the worse of the two decides PASS/WARN/FAIL. Two missing elements
  is a fail on its own. **Honest limit, stated in the code too:** it detects
  whether those signals are *present*, not whether they are *good*. It cannot tell
  a real question from a rhetorical one. It catches the piece that never tries; a
  human still has to read it.

- **BOTTOM LINE UP FRONT, AND WRITE IT PLAIN.** This is the second rule because a
  reader told us on 2026-08-16 that the newsletter had become too opaque, and the
  archive agreed: median Flesch-Kincaid grade **7.8**, consensus grade **9**, only
  13 of 167 works at grade 6 or below. It had also drifted — the first twenty
  issues ran grade **6.8** and ~1,000 words, the last twenty ran **7.9** and
  ~1,270. Harder and longer, gradually, without anyone choosing it.

  Two requirements, both checkable:

  1. **The finding goes in the first breath.** The deck and the opening sentences
     state what happened and the number it rests on. Do not build to it. Do not
     set the scene. A reader who stops after two sentences should still have the
     point. *"A weak team wins 29 games out of 100 over a full season. In one
     sudden-death game it wins 48."* — that is an opening. *"Yesterday's piece
     found that a fan's deepest wound is always the identical injury…"* is a
     throat-clear.
  2. **Target a sixth-grade reading level.** Flesch-Kincaid **≤ 6.0**;
     6.0–7.0 is a warning; above 7.0 the draft is not ready. Practically: average
     sentence under ~14 words, few sentences over 25, plain words over Latinate
     ones (*about* not *approximately*, *shows* not *demonstrates*, *so* not
     *consequently*), one idea per sentence.

  **Run the check before queueing anything:**
  ```
  python3 scripts/check_readability.py queue/NNN-slug.html
  ```
  It reports the grade, flags long sentences, lists long words with short
  replacements, names AI/opacity tells drawn from the `humanizer` skill, and says
  whether a number appears in the opening. Autopublish runs it too, as a warning
  rather than a block.

  **Plain is not dumb, and plain is not soulless.** The `humanizer` skill
  (`~/.claude/skills/humanizer/SKILL.md`) is the reference for voice: vary
  sentence rhythm, have opinions, admit uncertainty, cut the promotional
  adjectives. Short sentences with nothing behind them are worse than long ones.
  The depth belongs in the concept primer and the methods box — the issue itself
  should be readable at a bus stop.

- **NO GAMBLING TENOR. STATISTICS SET EXPECTATIONS.** Set by the editor
  2026-11-27: *"I don't want gambling and all of that to be even a tenor at all
  in this ... Don't denigrate it by adding in some divisive material like
  gambling."* Picking (the family pool, our own forecasts) is fine; betting is
  not.

  **The point spread stays, read as a PRIOR, never as a wager.** Clarified the
  same day: *"Point spread is designed to communicate uncertainty ... expectation
  is your priors ... Not to be gamblers, but to really be thoughtful."* So:

  - **Translate every line into a chance.** *"Dallas was favored by 8.5 points,
    which means it was expected to win about 79 in 100"*, never *"Dallas closed
    at −451"*. The closer the spread, the more uncertain the game; say that.
  - **Teach the reader what kind of number it is.** A line is a prior set before
    kickoff and then moved by *behavior* (where the money goes), so it balances
    the two sides and carries the house's margin. Explaining that mechanism is
    education and is welcome; it is how a reader learns to interpret the number.
  - **Say "the crowd", never "the market".** The editor, same day: *"The market
    just is money ... But the crowd is decision making. That's what I care
    about."* A spread is a crowd's judgment, updated as people act on it; that
    is the Good Judgment Project's idea, and it is what we teach.
  - **Never the betting tenor.** No tips, no picks against the spread, no
    "covering", no "sharps", no "lock of the week", no payouts. Our own forecasts
    are framed as expectations and graded as forecasts.
  - Leave the tools alone (Odds Board, What to Watch, game cards); change the
    framing in what we write.

  The educational purpose is what sets this paper apart from every other sports
  page, and betting copy is what makes it sound like all of them.

- **Refresh any live-standings piece the day before it publishes.** A queued issue
  freezes its numbers on the day it was written, and a headline built on a live
  standing can go false while it sits in the queue. This has now happened twice:
  #141 was written 2026-08-25 on "Boston has the best run differential in the AL
  East" and New York passed them two days later, +104 to +101, before it went
  out. Before a date-sensitive piece publishes, re-pull and check that the
  headline claim still holds. **Prefer a headline built on a gap that cannot flip
  overnight** (Tampa Bay is 50+ runs behind both chasers) over one built on a
  narrow lead (+101 vs +100).

- **Triple-verify every number**: Every statistic, record, score, streak, or standing published in an issue MUST be verified against at least 3 independent sources (e.g., ESPN, Baseball-Reference, MLB.com). If sources disagree, resolve the discrepancy before publishing. Never infer a number from another number (e.g., don't assume a losing streak grew by 1 because the record changed — check the actual game-by-game results). A newsletter built on statistical credibility cannot publish wrong numbers.
- **Single question per issue**: Every issue focuses on ONE statistical question.
- **No holiday specials**: Sports content only, no seasonal gimmicks. The ONE exception is MLB Opening Day — see below.
- **Opening Day is our New Year**: MLB Opening Day is the newsletter's annual anniversary. The Sports Page launched on Opening Day 2026 (March 27 — the Skenes 67.5 ERA issue). Every future Opening Day gets a special retrospective issue: the year in review, prediction accuracy across the full "Sports Page Year," milestones hit, lessons learned. Plan this in advance. The "Sports Page Year" runs from Opening Day to Opening Day — some years will be 365 days, others may gain or lose a week as MLB's schedule shifts. That's fine. No other holidays are observed, but Opening Day is not a holiday — it's the new year.
- **No name-dropping**: Do NOT label who in the family roots for which team. Cover the teams naturally. They know who they are.
- **Milestone issues**: Special treatment at #50, #100, etc.
- **Issue numbering**: Reader-facing numbers assigned at PUBLISH TIME, not creation time. Internal filenames keep their creation-order numbers.
- **Topic variety — no back-to-back**: NEVER publish two articles in a row on the same topic, sport, or series. If yesterday's issue was college football, today's must be something else. Three in a row on the same topic is forbidden unless a genuinely extraordinary event demands it (think: "sports as we know it ends" level). When selecting from queue/, check what was published yesterday and pick a DIFFERENT sport or topic. The EO series, for example, should be interleaved with MLB, NFL, NHL, or other content — never run consecutive EO parts on consecutive days.
- **Benched pieces have documented revival triggers.** A file kept in `queue/`
  but left out of `QUEUE_ORDER.txt` is benched on purpose. Before restoring one,
  read `tracking/back-burner.md` — it records *why* each is held and *what brings
  it back*. Never delete a benched file, and never tidy one into the order
  without checking its trigger. `088-sorsby` in particular is held for a
  one-year follow-up in 2027 **and** is Sal's Column, so it can never be
  autopublished under any circumstances.
- **NEVER auto-publish as Sal**: Sal is a guest columnist with a rare cadence (once every 2-3 weeks max). The scheduled agent must NEVER write in Sal's voice, publish a file bylined "By Sal", or generate Sal's Column content. Sal only writes when the human user explicitly invokes him ("let Sal take this one"). If a queued file is bylined as Sal, SKIP it and pick a different file. The one exception is a `sal_approved:` date the editor typed into the file (see PUBLISH-META); it works for that single day only. See SKILL.md "Sal's Column" section for the full persona/rules.

### Sealed pre-registration (`scripts/seal.py`)

From week 4 of the 2026 season, The Sports Page's own pool reasoning is
**pre-registered**: written before kickoff, moved out of the repository, and
committed only as a SHA-256 of its exact bytes. After the games `--reveal` puts
the text back and recomputes the digest; a single changed character and the reveal
is refused.

```bash
python3 scripts/seal.py --seal tracking/sports-page-picks-2026-w4.md --unlock 2026-09-25T19:00
python3 scripts/seal.py --list
python3 scripts/seal.py --reveal --week 4
```

**Why it exists.** This paper grades its own forecasts in public and the weakest
link is the *reasoning*. Anyone can write a rationale after a result and sincerely
believe they thought it beforehand &mdash; that is memory working normally, which
is precisely why a promise not to do it is worth nothing. A digest is worth
something: `sha256sum` settles it without anyone trusting us.

**Three properties, all tested:** the plaintext leaves the working tree so
"sealed" is not a fiction; `--reveal` refuses before the stated unlock time, which
stops the subtler cheat of revealing early and selectively when the picks happen
to be landing; and a tampered vault file produces a digest mismatch and publishes
nothing.

**Honest limit, stated in the code too:** this is not secrecy against an
adversary. The vault is a plain file under `~/.local/share/sports-page/sealed/`
and anyone with the machine can read it. It proves the text existed *unchanged at
seal time*, which is the only property a scorecard's honesty actually needs.

### The family picks ledger

`data/picks-ledger.json` records every confidence-pool pick with the model's
probability, the spread it came from, and the public split. `tracking/picks-ledger.md`
is the human-readable version. Update with `python3 scripts/picks_ledger.py --update`
and read it with `--report`.

**The point is calibration, not the score.** One 71% pick losing means nothing;
71% picks lose 29% of the time by construction. The question is whether the whole
band of 71% calls wins about 71% across a season, and that needs 25+ resolved
games before it says anything. The report prints that warning itself so nobody
reads a five-game sample as a verdict.

By November this becomes an issue: a calibration curve of our own published
forecasts. We ask other people for error bars constantly; this is the one place
we can be held to the same standard.

## Team & Sport Priorities (in order)

1. Notre Dame Fighting Irish football — always, year-round
2. College football — during season; off-season only when ND is involved
3. NY Mets (MLB) — during season
4. NY Rangers (NHL) — when doing well
5. NY Jets (NFL) — plus Raiders, Bills, Seahawks for the extended family
6. Any player with an amazingly great or horrible performance
7. Basketball — college, WNBA and NBA — is Jeff's beat (joined the board 2026-10-31). WNBA and
   college basketball are open to anyone. **The NBA has a pitch count:** a piece only when Jeff
   writes or champions it, and at most one NBA piece in any two weeks. Topics `CBB`, `WNBA`,
   `NBA` share the basketball glyph. Season plan: `tracking/season-rotation-2026-27.md`

## Sport-Season Calendar (topical relevance)

The newsletter exists in time. Each month has a different mix of what is actually happening in the sports world, and good editorial judgment matches today's issue to today's news cycle. This calendar tells Claude what is "live" and what is dormant in any given month, plus which annual events warrant pre-planned special treatment.

### Monthly mix — what is in season

| Month | Active cycles |
|---|---|
| **January** | NFL playoffs / Super Bowl buildup; CFP National Championship (early Jan); NHL/NBA mid-season; MLB hot stove finishes; CFB recruiting Signing Day (early-Jan/Feb) |
| **February** | Super Bowl (1st or 2nd Sunday); NHL/NBA all-star; MLB spring training opens (mid-month); CFB National Signing Day (1st Wed of Feb) |
| **March** | MLB spring training; March Madness Selection Sunday + tournament; **MLB Opening Day late March** (newsletter anniversary) |
| **April** | MLB Opening Week; NBA/NHL playoffs begin; The Masters (early April); NFL Draft (last week) |
| **May** | MLB regular season; Kentucky Derby (1st Saturday); Preakness (3rd Saturday); Indy 500 (Memorial Day weekend); NBA/NHL conference finals |
| **June** | Stanley Cup Final; NBA Finals; US Open golf; Belmont Stakes (early June); College World Series; MLB regular |
| **July** | MLB All-Star Break (mid-July); Wimbledon; Open Championship golf; MLB trade deadline (end of month) |
| **August** | NFL preseason; CFB season opens (last week); MLB pennant races; US Open tennis begins |
| **September** | NFL Week 1; CFB conference play; MLB final stretch; US Open tennis finals; WNBA playoffs |
| **October** | MLB playoffs / World Series; NFL mid-season; CFB mid-season; NHL/NBA seasons open |
| **November** | NFL stretch run; CFB rivalry games (Thanksgiving week); MLB awards season; CFP rankings begin; NBA early season |
| **December** | NFL playoff picture; CFB bowl games / CFP first round; NHL/NBA mid-season; MLB Winter Meetings |

### Tentpole annual events worth pre-planned issues

These are the days the calendar bends around. Each warrants its own issue, planned in advance when possible. The Opening Day anniversary is the only one whose framing was set when the newsletter launched; the rest are open formats.

- **MLB Opening Day** — newsletter anniversary. The "Sports Page Year" begins. Year-in-review issue: prediction accuracy across the full year, milestones hit, lessons learned. (Rule already in "Editorial Rules" above; this entry is the cross-reference.)
- **MLB First Day of Spring Training** (mid-February) — pitchers and catchers report; the year's first baseball issue.
- **Super Bowl Sunday** — eve-of preview + morning-after retrospective. Two issues, one weekend.
- **March Madness Selection Sunday** — bracket math piece (seed-vs-seed historical win rates, Cinderella conditions).
- **The Masters Sunday** — winner-takes-Augusta retrospective, with field-quality stats.
- **NFL Draft Round 1** — pick-by-pick statistical analysis, focus on AFC family teams (Jets, Bills, Raiders, Seahawks).
- **MLB All-Star Break** — first-half review issue; predictions reset; second-half projections.
- **MLB Trade Deadline** (end of July) — what the contenders did, with log5 swings.
- **World Series Game 1** — series preview with log5/Bayesian projection.
- **CFB Rivalry Week** (Thanksgiving) — Notre Dame's most-watched stretch; statistical retrospective on the rivalries the Irish play (USC, Stanford, Navy, plus current ACC/SEC matchups).
- **CFP National Championship** — annual title piece.
- **Pre-Season Simulation (recurring genre, one per sport per year)** — drops the week before each sport's regular season starts. Takes consensus pre-season expectations (Vegas win totals or equivalent) as the prior, applies a just-noticeable-difference threshold, and forecasts every regular-season game deterministically (or as a coin flip if the gap is within JND). Outputs: expected standings, playoff seeds, championship pick. The forecast is *intentionally* honest about uncertainty — most games near the JND threshold are explicit coin flips, not forced predictions. Sunday Editions grade weekly against this baseline. Schedule:
  - **NFL Pre-Season Sim** — last weekend of August (before Week 1 kickoff)
  - **CFB Pre-Season Sim** — last weekend of August (before Week 0/1)
  - **MLB Pre-Season Sim** — MLB Opening Day (bundles with newsletter-anniversary issue)
  - Methodology established in the "Pre-Season Simulation Framework" Methods piece. Use that as the recipe each time.

### Editorial guidance on topical relevance

- **Stay in season.** A January Mets piece is allowed but must justify its timing — hot-stove move, free agency, prospect news. Off-season Mets pieces about regular-season game logs are dead on arrival.
- **When multiple sports are simultaneously live**, prefer the one with the most recent extreme/counterintuitive stat. The newsletter's identity is THE stat, not THE league.
- **Date-sensitive pieces decay fast.** A "Mets are 20–26 through 46 games" piece must publish within ~7 days of the underlying data. Drafts that miss their window go to reserve/ for archive, not the front of QUEUE_ORDER.
- **The calendar interacts with the variety rule.** When choosing from the queue, prefer pieces whose sport is in active season. If two pieces are otherwise equivalent, the in-season one wins.
- **Sundays remain Sunday Edition only** — see the Sunday Edition Workflow in the Publishing section above. The seasonal calendar does not override this.

## Design System

Editorial broadsheet aesthetic (aged newsprint, NOT tech blog):

- **Fonts**: Playfair Display (headlines), Libre Baskerville (body), Roboto Mono (stats) — Google Fonts
- **Palette**: `--ink: #1a1208`, `--cream: #f5f0e8`, `--aged: #e0d8c5`, `--rust: #b83a1e`, `--steel: #2c4a6e`, `--gold: #c9962a`
- **Copy CSS from existing published issues** — do not invent new styles
- **Every page carries the emblem** (the navy S with the normal curve), set by the
  editor 2026-10-15. `python3 scripts/add_emblem.py --check` lists any page
  without it; `add_emblem.py FILE` stamps one, idempotently. The publisher stamps
  every issue it ships, and the odds and newsroom builders stamp their own output.
  It sits beside the paper's name and steps above it on phones, so the name never
  wraps. The homepage has its own larger lockup instead: the emblem exactly as tall
  as the kicker, name and tagline beside it, the pair centered. Prominent, not gaudy.

## Statistical Models

| Context | Model | Prior |
|---|---|---|
| Pitching ERA | Gamma-Poisson | `alpha = 0.1 + career_ER, beta = 0.1 + career_IP` |
| Batting/FG%/completion | Beta-Binomial | `alpha = career_successes + prior_alpha, beta = career_failures + prior_beta` |
| Win percentage projection | Beta-Binomial | Prior from preseason + observed W/L |

## Current State (update this when publishing)

Published: 277 issues (#1-277)
Queue: 13 articles ready (088-sorsby-supplemental-bet, 104-payroll-explosion-arms-race, 206-rivalry-leverage, 243-ballpark-novelty, 244-fumbles-bounce, 245-kentucky-fade, 246-penalties-habit, 247-georgia-first-quarter, 248-play-action [held], 249-coach-shelf-life [held], 250-coach-three-seasons [held], _TEMPLATE)
Concept primers: 29 published (latest: concepts/nash-equilibrium.html, Concept No. 29)
Reserve: 2 evergreen pieces (incl. sunday-recap-template.html)
Goal: 223 issues remaining of 500
Last published: Issue #277 — "Thirteen Steelers Came From Four Schools. Luck Does That 22 Times in 100." (241-where-they-work.html) on January 2, 2027
