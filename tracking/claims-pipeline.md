# The claims pipeline — collect the press's arguments, then test them

Set by the editor 2026-12-22: *"a collector of claims and an evaluation of those claims."*
The thesis it tests: most sports columns build a whole argument on **one variable**, when
outcomes usually turn on **moderators** (it matters only when, only for, only against).

## For the board — three steps, about a minute

1. Read a column that rests its case on one number or one fact (a layoff, a record in
   road games, "defense travels"), from any outlet, paywalled or not.
2. Copy the **whole text** and paste it into an email to **ideas@thesportspage.net**.
3. Subject line starts **`CLAIM:`**, then the writer and topic, e.g.
   `CLAIM: Mandel — bye teams are rusty`. If you like, add one line at the very top:
   *what you think it gets wrong.* That's it.

Links alone don't work for paywalled pieces, so paste the text. Nothing you send is
republished: the text is read once, kept privately, and never goes in the public repo.

## On the desk

| step | what | where |
|---|---|---|
| collect | search Gmail for `subject:CLAIM:`; save each body with header lines (Writer, Outlet, Sport, Date, URL, Title, Sent-by) | `~/.local/share/sports-page/claims-inbox/` (private, mode 700) |
| extract | `python3 scripts/water_cooler.py --paste FILE` — the numbers it uses, plus the **argument**: conclusion, what it rests on (with a verbatim quote, or none), other variables, conditions named | `data/watercooler/claims.jsonl`, `channel: "board"` |
| tally | `python3 scripts/water_cooler.py --board` — by writer: what they rest on, how often they name a condition | terminal |
| test | for each testable argument, our test against a primary feed, with a receipt and an interval | `data/watercooler/verdicts.jsonl` (by hand) |
| print | a claim becomes an issue when the test is in; a writer's tally becomes a piece after ~20 columns | queue |

**Verdict record** (one JSON line each): `url`, `rests_on`, `test` (what we ran),
`receipt` (script path), `result` (a count with its interval), `moderator` (the condition
the column left out, if we found one), `verdict` (`holds` / `holds-only-when` / `does-not-hold`
/ `cannot-tell`), `date`.

## Rules

- **The model is an extractor, never a judge.** It records what the column argued. Every
  verdict is ours, from a primary feed, with a receipt.
- **No article text in the repo**, ever. The ledger stores the outlet, writer, headline,
  the claims and at most one verbatim sentence. Print at most one short quote per piece.
- **Sent-by is a first name only.** No addresses in the repo.
- **Critique the argument, not the person.** The piece says which variable the column
  leaned on and what the data show; it does not mock the writer.
- `cannot-tell` is a legitimate verdict, and says so in print.

## The prognostication ledger (data/watercooler/predictions.jsonl, from 2026-12-22)

Every forecast that names a winner, with the chance it gave, logged before the game and graded
on a primary feed afterward (Brier score: 0 is perfect, .25 is a coin flip). **Every expert is
graded beside the crowd** (the printed spread turned into a chance), because picking winners
straight up looks impressive when favorites win about 70 in 100. "Beats the crowd's favorite"
is the bar. That is a forecast grade, not a betting tenor.

Most columns never name a winner: of the first 29 forward-looking arguments on the board
ledger, only a handful can be graded at all. Count that too. A claim that can't lose can't be tested.

First batch: The Athletic's projection for the four quarterfinals (printed in Emerson and
Sampson's 12/20 first look). It is more confident than the crowd in three of four.

## Reader comments (from 2026-12-23)
The CLAIM button (v4) appends any text the sender highlighted before clicking, under a
"[highlighted by the sender ...]" line. Commenters are private people: in the ledger,
record what a comment points out (as an argument note), never the commenter's name or handle,
and never quote a comment verbatim in print.

## Playoff-odds forecasters (from 2026-12-28)
Readers lap up playoff percentages; nobody grades them. Editor: *"pull all of them ... stay on
top of this stuff."* `scripts/playoff_forecasts.py` runs in the daily job and snapshots every
forecaster we can read for free (ESPN FPI; the crowd, i.e. our Odds Board built from point
spreads) into `data/forecasts/nfl-playoff-odds.jsonl`, one row per team per day; `--report`
prints where they disagree. Paywalled models (The Athletic's, Austin Mock's) come in through
CLAIM pastes and go straight into `predictions.jsonl` with
`"rule": {"type": "nfl_season", "season": 2026, "team": "...", "market": "playoffs|top_seed|title"}`,
which `sunday_auto.py` grades from ESPN's standings and the Super Bowl result. First batch,
2026-12-28 (before Giants-Lions MNF): 11 playoff chances x 3 forecasters, 14 Super Bowl chances x 2,
6 No. 1 seed chances (The Athletic only). Biggest spread that day: Browns, ESPN 33 / Athletic 39 /
crowd 52. Still to add: other readable models (theScore, NYT's simulator are not open feeds;
paste them in via CLAIM).
