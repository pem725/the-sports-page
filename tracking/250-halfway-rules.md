# Issue #250 (Sat 2026-12-05): halfway to 500. Draft rules for the editor

Set 2026-11-30. The editor: *"show why the error matters and why these heuristics,
like when you grab a number, make sure that the number has been vetted."* 250 is
the **semiquincentennial**, the same word the country used for its own 250th
this July.

**Status: DRAFT for the editor to cut, reorder and rewrite in his own words.**
Every number below is in `scripts/receipts/250-halfway.py` and passes
`check_receipts.py`. Mark each one with `data-claim` when it goes into the piece.

---

## Working headline (rules 3 and 6 of the headline guide: admit error, absence)

> **Halfway to 500. Here Are Four Numbers We Got Wrong.**

Deck: *Two hundred fifty issues in, we re-ran our own math and found four
mistakes. Each one teaches a question you can ask of any number, and each one
taught us to build a check so it can't happen quietly again.*

---

## The rules (the reader's takeaway: six questions for any number)

### 1. Ask who re-ran it.
**The case.** In April we projected the Mets for 80 to 82 wins after a 7-14
start. Our own code said 76. Nobody ran the code against the sentence. They
finished 74.
**Why it matters.** A fan who believed 80 believed in a wild-card race that the
math never promised. A number is not finished when it is computed. It is
finished when someone checks that the words say what the computation said.
**Ask:** *Did anybody reproduce this, or is it the first draft?*

### 2. Count what already happened only once.
**The case.** Same Mets mistake, from the inside. We multiplied the win rate by
all 162 games, but 21 were already played and 7 already won. Those are banked.
Banked wins plus a rate times the games *left* is 76; the rate times the whole
season re-counts April.
**Why it matters.** Every "on pace for" graphic makes the opposite version of
this mistake. The past is fixed. Only the future is uncertain, so only the
future gets the estimate.
**Ask:** *Is this forecast re-counting something that has already happened?*

### 3. Say it back as a full sentence.
**The case.** Our first issue said there was a 34% chance Paul Skenes never got
his ERA back to 1.97 that season. The model said the opposite: in 34 of every
100 simulated seasons he *did*. Right number, wrong sentence. He did it in his
eighth start.
**Why it matters.** A probability is only as good as the outcome it is attached
to. Flip the outcome and the number means the opposite.
**Ask:** *34 in 100 of what, doing what?* Read it aloud with its noun and verb.

### 4. Ask: the best of how many tries?
**The case.** Our S&P 500 joke found the Mets "statistically significant": they
lost when the market rose. We had tested six teams and reported the strongest.
Six unrelated teams produce a result that strong about 23 times in 100, and the
right test for a table that small gives p = 0.11, not under 0.05.
**Why it matters.** Whoever shows you one striking result has usually looked at
many. You see the winner, not the search.
**Ask:** *How many things did they check before this one?*

### 5. Ask how many cases it rests on.
**The case.** That Mets "finding" rested on 13 days. One cell of the table
expected less than one day. Small tables are where loud results are cheapest.
**Why it matters.** A big effect from a small sample is the most common way to
be fooled, and the most fun.
**Ask:** *Out of how many?* Numerator and denominator, every time.

### 6. Ask what the yardstick is.
**The case.** Our stabilization card said each number was where a stat becomes
"half ability, half luck." The published thresholds use a stricter bar, about
70% ability; the half-and-half point for batting average is about 390 at-bats,
not 910. We also mixed at-bats with plate appearances.
**Why it matters.** "Stabilizes at 910" sounds like a law of nature. It is a
convention someone chose. Two analysts can quote different numbers and both be
right, if they use different yardsticks.
**Ask:** *Measured how, and against what bar?*

---

## The house rule (what we changed, as proof we follow our own advice)

Two checks now run every day before anything publishes:

- **Receipts.** Every estimate in a piece names the script that computed it, and
  the publisher re-runs it and compares. If the words and the code disagree, the
  piece does not go out. (Applied to our four mistakes, it flags every one of
  their numbers: 80 against 76, "never" against 34 returning, and so on. Honest
  limit, say it: it checks the number, not the sentence. Rule 3 still needs a
  person.)
- **Known answers.** Every model we use must first find a truth we planted in
  made-up data, and its 90% ranges must hold the truth about 90 times in 100.
  The old Mets method misses by almost 4 wins after a bad start and fails that
  test; the old stabilization code returns half the right answer and fails too.

Close, in his voice: *Halfway is a good time to check the instruments.*

---

## Notes for the build

- Sunday Edition No. 035 (the next day) carries the short corrections line in
  `tracking/sunday-035-must-include.md`; point it at #250 instead of repeating.
- Link each case to its correction box and its Deeper Dive.
- Figure idea (every issue gets one): four rows, printed number vs re-run number,
  with the 90% range for the Mets bar. Error bars on every bar.
- Run check_readability, check_voice, check_headline, check_receipts before queueing.
