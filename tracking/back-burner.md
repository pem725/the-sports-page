# The Back Burner — pieces held deliberately, and what brings them back

Not a graveyard. Every file here is finished or near-finished work that is
*waiting on something*: a date, an outcome, a cooled-off news cycle. The purpose
of this file is that the trigger survives the session that noticed it.

**A benched file is kept in `queue/` but left OUT of `QUEUE_ORDER.txt`.** That is
what stops autopublish taking it. Do not delete a benched file, and do not
"tidy" it back into the order without checking the trigger below.

---

## Released 2026-11-04 — `197-staff-drain` (was held 2026-11-03 for a non-CFB slot)

Trigger met: `198-simmons-counterfactual` (NFL) queued Tue Nov 10 after 196, so 197 runs Wed Nov 11.


Part 2 of the coaching pair; part 1 (`196-coaching-dna`) is in the order for
Mon Nov 9. Both are CFB, so 197 cannot follow 196 directly. **Trigger:** as
soon as a non-CFB piece sits after 196 in QUEUE_ORDER.txt, add 197 after it.
It is `keeps`, so it also serves as evergreen buffer. It links to
`published/196-coaching-dna.html`, so it must never run before 196.

## The Mets season scorecard — not yet written

**Status:** WRITTEN. Trigger fired; published as `175-mets-scorecard.html`, queued Tue 13 Oct.
Final record 74-88 confirmed from the MLB Stats API. The payroll precondition was NOT
met -- Spotrac 403s and Cot's serves a bot-protection page -- so the piece carries no
cost-per-win line and says why.

The Mets were eliminated 2026-09-15 at 69–81. The piece grades every Mets forecast
we published this year, and the finding is that our gloomiest number was our most
accurate while every upward revision was wrong. Full receipts, quoted from the
archive, are in `tracking/mets-season-scorecard.md`.

**Do not draft it early.** Grading a season with twelve games unplayed repeats the
exact impatience the piece is about. Two hard preconditions before writing: the
final record from the MLB Stats API rather than a projection, and a payroll figure
verified from a named source — the ~$375M in circulation is unsourced session
notes, and cost-per-win is the line everyone will quote.

---

## `104-payroll-explosion-arms-race.html`

**Status:** benched for topic saturation, not for quality.

The queue was beating the payroll drum too hard. Bring it back when several
weeks have passed without a money/payroll piece, and check the recent run before
restoring it to `QUEUE_ORDER.txt`.

## Benched 2026-09-06 — sport out of season, by editorial direction

The paper alternates **college football and baseball only** until baseball ends,
then college football and the NFL. These two are held, not dropped, and neither
has rotted:

- ~~**`140-one-kick.html`**~~ **RELEASED 2026-09-30** to Thu 8 Oct. The trigger
  fired when the regular season ended on 27 September. Figures checked before
  restoring, as the note required: the piece rests on kickers making 80.3% from
  43 yards, which is a historical base rate and does not decay, and Gene's
  question stands whenever it is answered. The `dated` tag refers to the week-1
  moment that prompted it, not to anything the argument depends on.
- ~~**`149-where-players-die.html`**~~ **RELEASED 2026-09-23** to Mon Sep 28. Its
  trigger was "the day the NFL becomes a rotation sport," and that day had already
  passed unnoticed — two NFL pieces were queued this week while this one sat
  benched. It passes every check and its headline, *We Were Wrong About
  Cleveland*, is the one `CLAUDE.md` calls the strongest the paper owns.
  **Lesson for this file: a trigger nobody re-reads is not a trigger.**

Neither is in QUEUE_ORDER, so autopublish cannot pick them up. Restore both by
adding them back to the order once the NFL is in rotation.

## Released 2026-09-09 — `147-talent-addresses` is back in the order

The Detroit run-differential piece (`153-one-run-luck`) landed as the baseball
piece the rotation was short of, which was the stated trigger. 147 now publishes
Wed 16 Sep. Section kept for the record.

## Held 2026-09-09 — waiting on a non-CFB slot (RESOLVED)

- **`147-talent-addresses.html`** (CFB, where elite recruits actually come from).
  `keeps`, so nothing rots. Held only because the queue currently carries three
  college football pieces and two of anything else, which cannot be interleaved
  without a clash. *Revival trigger:* the moment one more baseball piece lands —
  the Detroit run-differential story is the obvious one.

## Held 2026-10-31 — `193-lockout` waits for the week of Nov 23

**Queued 2026-11-18 for Tue 11/24.** News checked that day: no deal; MLB's Nov 3 offer delays a hard cap to 2028, union still opposes any cap, so the piece's premise holds. Re-check Monday 11/23; if a deal is signed, pull it from QUEUE_ORDER.

- **`193-lockout.html`** (MLB labor: "The Last Time Owners Asked for a Cap, Nobody
  Won the World Series"). `dated`: it must run before the agreement expires
  Dec 1. Held out of QUEUE_ORDER only because the order is sequential and a line
  appended now would publish Fri 11/6. *Revival trigger:* when the queue reaches
  the week of Nov 23, insert it there (Mon 11/23 or Tue 11/24), with no MLB piece
  the day before. *Before it runs:* re-read the news. If a deal was signed, kill
  it or rewrite it as a "the five-in-six didn't happen" piece; if a side moved
  off the cap, the "new system" coding changes. The numbers come from
  `scripts/work_stoppages.py --offline` and `data/stoppages/`.

- **REVIVED 2026-11-26, now in QUEUE_ORDER after 222.** **`220-what-repeats-receivers.html`** (What Repeats, Part 5 of 5: "7 Scores, Then 17,
  Then 8. Same Player."). `keeps`. Held out of QUEUE_ORDER on 2026-11-26 only for the
  rotation: Part 4 (pass rush, NFL) runs Mon Dec 7, and Part 5 is NFL too. *Revival trigger:*
  as soon as a non-NFL piece follows Part 4, slot Part 5 right after it, so the series
  finishes within the week. Its "The series" box already lists all five parts.

- **REVIVED 2026-11-26 (editor approved the PJ Magoo shout-out and the paper citation), now in QUEUE_ORDER after 219.** **`222-one-tool.html`** ("One Tool Would Have Cost Us 83 of Our 207 Answers.", Methods, `keeps`).
  The editor audited 20 codes on 2026-11-26 and agreed with 18. His forecast objection led to the
  expected-value recount (121 strict -> 83 conservative), now in the piece. *Revival trigger:* his
  answers on (1) whether the public shout-out to co-author Patrick McGovern ("PJ") may include family
  team allegiances (the house rule says no), and (2) overriding Sean's old note against citing his
  academic papers (he asked for the 2010 tool-based science paper explicitly). Then slot it on any
  day after a non-Methods piece.

## Held 2026-11-27 — `206-rivalry-leverage` superseded by its own rerun

- **`206-rivalry-leverage.html`** ("Sixty Games This Week. The Big One Isn't on Saturday.",
  CFB, `dated`). Drafted 2026-11-18 from the Nov 17 CFP ranking and never queued. The Nov 25
  rerun on the Nov 24 ranking (`research/cfp-committee/rivalry/leverage.json`, frozen in
  4cd49e7) changed the answer: USC at UCLA, a **Saturday** game, now carries the biggest expected
  move (46), ahead of Nebraska at Iowa (34). The headline is false on current numbers, and
  Nebraska-Iowa kicked off Fri 11/27 at 12:08 pm ET, inside the bot's late-cron window.
  The analysis itself lives on in Scorecard No. 3, which grades the frozen predictions.
  *Revival trigger:* rivalry week 2027, as a template: rerun `rivalry_leverage.py` on that
  year's final ranking before rivalry week and rewrite every number. Never publish this text as-is.

## Released 2026-12-31 — `246-penalties-habit` queued for Fri 1/8 (was held the same day)

- **`246-penalties-habit.html`** ("The Most-Flagged Teams Stay That Way. Nobody Loses More
  for It.", NFL with college, `keeps`). Written on the editor's ask the same night as 245; he
  asked for both pieces and only 245 queued ("write both ... but just cue one for Wednesday").
  NFL 2006-2025 and college 2025-2026: penalties repeat within a season (35 and 37 of 100
  most-penalized teams stay there, chance 25) but show no link to scoring margin in the other
  games, and the habit carries over a coaching change about as well as without one (46 vs 42).
  The body date (Jan 8) is provisional. *Revival trigger:* the editor picks a date, or a
  `keeps` slot opens and the buffer needs it. Check the headline with him first: "Nobody"
  speaks for teams as a group (the margin gap's range is -1.4 to +0.9 points), not every team.
  *Released:* the editor queued it for Friday, Jan 8, the same day it was written.

## Held 2027-01-01 — `248-play-action` written, waiting for a non-NFL piece ahead of it

- **`248-play-action.html`** ("You Don't Need a Running Game to Fake One.", NFL, `keeps`). The
  editor's question after Notre Dame-Iowa (does running the ball set up the pass?), written on his
  yes the same day. Appending it would land Sat 1/9 right after Fri 1/8's NFL penalties piece (a
  back-to-back clash), and no other piece can be reordered without moving penalties off the
  Friday the editor chose. *Revival trigger:* any non-NFL piece queued for Sat 1/9 (a CFP
  semifinal piece fits); then 248 takes Mon 1/11. Body date is already Jan 11.

## Held 2027-01-02 — `249-coach-shelf-life` written, waiting for a clean NFL slot

- **`249-coach-shelf-life.html`** ("Second-Time NFL Coaches Win No More Than First-Timers.",
  NFL, `keeps`). The editor's question after the WSJ column on Belichick (claims ledger,
  2027-01-02): evidence first. Written on his "write it and hold it." Second-job coaches
  +0.9 wins a season vs first-timers +1.5 (gap -2.2 to +0.9); 88 of 98 ended tenures below
  the coach's best year there; Belichick .77 with Brady starting, .46 without. *Revival
  trigger:* a slot after a non-NFL piece (248 play action is also NFL and waits for the
  same thing). Body date Jan 13 is provisional.

## Held 2027-01-02 — `250-coach-three-seasons` (The Coaching Clock, Part 1)

- **`250-coach-three-seasons.html`** ("Judging a Coach on One Season Is Worse Than Guessing.",
  NFL, `keeps`). The editor's front-end question: how many games until we know a coach? Trusting
  year one misses the rest of a career by 2.3 wins a season, calling him average by 1.1; half of
  30 long-career coaches sit within a win a season of their career record only after ~55 games.
  *Order:* Part 1 runs BEFORE `249-coach-shelf-life` (now Part 2, the back end). *Revival
  trigger:* non-NFL pieces to interleave (248, 250, 249 are all NFL); college basketball pieces
  are the planned filler. The age test (Part 3?) uses `research/coach-age/dob.json`.
