# One widget, made well: the publishing overhaul and the quality program

Started 2026-12-03 on the editor's instruction: *"We have one simple widget to produce, and
that is an outstanding sports page... like Frito-Lay, we're only making the classic potato
chip."* Deming's total quality management, applied to one issue a day, on the way to #500.

We are not selling to an audience. We are selling ideas, and the price is a reader's time.

---

## Part 1. Why now: this week's three failures had one cause

| date | what the reader saw | cause | hidden by |
|---|---|---|---|
| Mon 11/30 | two issues five hours apart | runner on UTC; a 13-hour-late cron thought it was Tuesday | — |
| Wed 12/2 | issue at 1:08am | cron is UTC and ignores daylight saving | crons ran 2+ hours late all fall |
| Thu 12/3 | no issue by 5:30am | a *reporting* step exited 1 when a run was under 2 hours late | same |

All three bugs were in the trigger and the steps around the publish, not in the issue. Two of
them sat there for months because GitHub's lateness happened to cover for them. In Deming's
terms, the process was never in control. It only looked stable because one fault was masking
the others.

## Part 2. The publishing system

Five rules. Each one closes one of the failures above, or the one we can see coming.

**1. One trigger we own, with GitHub's as backup.** A machine that is always on (the AI box or
the workstation) runs `gh workflow run autopublish.yml` at 4:31am ET. A manual dispatch fires
in seconds, where a schedule fires whenever GitHub gets to it. The GitHub crons stay as
backups. The once-a-day guard and the 4:30 gate already make extra triggers harmless.
*Editor's call:* this is a standing, scheduled nudge, not the ad-hoc kind he asked to approve
each time (11/28). It publishes at the time we have always promised, never earlier.

**2. Only the publish can fail the publish.** Everything around it (lateness reports, the
board, odds, about page) is `continue-on-error`, or moves to its own workflow. Thursday's
failure was a reporting line that blocked the issue.

**3. A ledger, not inference.** `data/publish-ledger.json` records one row per day: date,
issue number, file, time published, run id. Today the guard has to work this out from git log
and index.html, and both readings have been wrong this month. The ledger is the single answer
to "did today ship?"

**4. Edit published issues in place, under rules the feed can rely on.** Buttondown emails
each new feed item it sees. Each item's identity (GUID) is the issue's address, so an edit is
safe as long as the address, date and title of every old item stay the same.
- `scripts/check_feed.py` compares every existing item's GUID, link, pubDate and title with
  the last commit and fails the push if any of them moved. It runs in CI on every push and in
  the publisher. A headline change on a live issue needs an explicit, logged override.
- Every post-publish edit goes through `edit_issue.py`, which writes a row to the corrections
  log (date, issue, what changed, why, who found it). A correction is a defect found after
  shipping: our most important quality signal, and today we have no count of them.

**5. A dead man's switch.** If no issue is live by 7:00am ET on a publishing day, the box
alerts (desktop notice plus a GitHub issue) while there is still time to act. The backward
check only finds a gap the next day.

## Part 3. The quality program: what makes the classic chip

Deming's first demand is an **operational definition**: a test anyone can run that gives the
same answer every time. Every indicator below has one, and most are measured by scripts we
already run.

### Critical-to-quality indicators, per issue

| # | indicator | operational definition | target | measured by |
|---|---|---|---|---|
| Q1 | **Accuracy** | corrections issued after publishing, per 100 issues | trending to 0 | corrections log (new) |
| Q2 | Numbers have receipts | every marked estimate re-runs and matches | 100% | check_receipts.py |
| Q3 | Scores verified | two feeds agree on every checkable score | 100% | check_scores.py |
| Q4 | **On time** | minutes from 4:30am ET to live | 0-15 | ledger |
| Q5 | Plain | Flesch-Kincaid grade | ≤ 6 | check_readability.py |
| Q6 | Reader's contract | question, answer, surprise, takeaway all present | 4 of 4 | check_readability.py |
| Q7 | Voice | written to the reader (you/we/imperatives) | "ok" | check_voice.py |
| Q8 | Headline | passes the ten rules | PASS | check_headline.py |
| Q9 | Figure | at least one chart, and the OG card shows it | yes | generate_og_images.py |
| Q10 | Understood | a stranger's cold read gets the answer and its number | yes | cold_read.py (AI box) |
| Q11 | Length | words in the issue | ~500-900 | check_readability.py |

### Outcome indicators (what the chip does for the reader)

The paper's whole aim is a reader who spends a little time and leaves thinking better. We
measure time and return, not dollars.

| # | indicator | definition | source |
|---|---|---|---|
| R1 | Reach | rank of the issue among the week's reads (public: rank only) | GoatCounter |
| R2 | Open rate | email opens / sends | Buttondown |
| R3 | Return | share of a week's readers who also read the week before | GoatCounter |
| R4 | **Water cooler** | reader questions, replies and forwards an issue starts | inbox log, reader-questions.md |
| R5 | Growth | subscribers, against the 2,000-by-#500 pace | Buttondown |

Counts stay inside the locked board ("rank, not counts" in public, until the editor says so).

### How we read them: control charts, not reactions

Each indicator gets a Shewhart chart: an individuals chart for grade, length and minutes late;
a p-chart for the defect rates. The limits come from the data. A point inside them is
**common-cause** variation. The system made it, and blaming the day's piece for it is what
Deming called tampering: the funnel experiment, where each correction makes the spread
worse. A point outside the limits, or a run of eight on one side, is a **special cause**. We
look for it and write down what we found.

This is the same lesson the paper teaches readers about streaks. We should be the first to
practice it.

### Deming's points, as they apply to one widget

- **Cease dependence on inspection.** Build quality in at writing time. Receipts did this:
  the number is checked when it is written, not hunted for at 4:30am.
- **Improve constantly, by PDSA.** Every change to the process gets a plan, a stated
  prediction, a check against the charts, and a decision to keep it or drop it.
- **Drive out fear.** The corrections log names the process failure, not the person. A
  correction someone finds is a gift.
- **Constancy of purpose.** One widget. Anything that does not make the chip better waits.

## Part 4. Program evaluation (a logic model)

| inputs | activities | outputs | short-term outcomes | long-term outcomes |
|---|---|---|---|---|
| board, contributors, reader questions, public data, scripts | pick (NEWSINESS), write, check, publish, correct | one issue a day; primers; Sunday grading | readers spend time, return, ask questions | readers resist bad inference: they ask for the base rate, the sample size, the interval |

What works and what doesn't gets answered at the seams: does NEWSINESS predict reach (R1)?
Does a lower reading grade predict return (R3)? Do reader-question pieces start more water-
cooler talk (R4)? Each one is a correlation we can measure, and a question we state before we
look.

## Part 5. Scope: what we cover

Football (college and NFL), baseball, and some hockey. Basketball when Jeff writes or
champions it (NBA at most once in two weeks); WNBA and college basketball open. **No soccer.**
None of us watch it, and a paper that explains numbers has to know the game behind them.
A soccer question from a reader gets a kind, plain reply saying so, and a pointer to the
method if the question is really about statistics.

## Part 6. Order of work

1. **Now:** the feed check (rule 4) — small, and it protects the subscriber list today.
2. Quality ledger v1: backfill Q2-Q11 for all published issues, so the charts start with
   history instead of an empty page.
3. Publish ledger and dead man's switch (rules 3, 5).
4. Own trigger (rule 1), after the editor approves it.
5. Split the refreshers into their own workflow (rule 2).
6. Outcome indicators and control charts on the locked board.
7. First quarterly evaluation, against the logic model, at #300.
