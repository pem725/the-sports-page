# The fallacy hunt: finding real articles that make each mistake

Started 2026-12-25 on the editor's ask: *"What would be things that we search for? ... I can
start using Gemini and ChatGPT to throw out different searches."* Every primer on the fallacy
shelf (`concepts/ROADMAP.md`) needs a real case: a real article that makes the move, with a
real number we can check. This file is the search kit.

## How it flows

1. **Search** with the phrase bank below, in any engine or assistant.
2. **Open the article yourself.** A search summary or an assistant's description is a pointer,
   never the evidence: assistants describe articles they did not read, and on 12/25 a web
   search summary invented a "no meaningful difference" finding that contradicted the study
   it was summarizing.
3. **Send it in** with the CLAIM button (claim.html), adding one line: `Fallacy: <name>`.
   Highlight the sentence that makes the move; the button carries the highlight along.
4. The desk logs the argument (claims.jsonl), and the case goes to the primer it illustrates.

Critique the argument, never the writer. One short quote per piece at most.

## The phrase bank

Each fallacy leaves fingerprints in the prose. Search for the fingerprint, add the sport and
the month, and expect most hits to be innocent: the point is to find the one that isn't.

| Fallacy | Search for |
|---|---|
| Post hoc (coaching change) | `"since the coaching change"`, `"since taking over" "have won"`, `"turnaround" first-year coach` |
| Texas sharpshooter / cherry-picked window | `"undefeated when"`, `"have won every game when"`, `"since Week"`, `"in games decided by"`, `"when leading at halftime"` |
| Gambler's fallacy | `"is due"`, `"due for a big game"`, `"law of averages"`, `"bound to turn around"` |
| Hot hand (both directions) | `"hot hand"`, `"can't miss"`, `"riding the hot hand"` |
| Relative risk without a base rate | `"times more likely"`, `"doubles the risk"`, `"fold higher risk"`, `"percent more likely"` + injury, concussion, turf |
| Regression to the mean read as cause | `"bounce back"`, `"regression candidate"`, `"sophomore slump"`, `"Madden curse"`, `"cover jinx"` |
| Outcome bias ("resulting") | `"gamble paid off"`, `"should have kicked"`, `"questionable call" fourth down`, `"second-guess"` |
| Hindsight / narrative | `"everyone knew"`, `"we should have seen"`, `"it was always going to"`, `"inevitable"` |
| Survivorship | `"every champion"`, `"all the great"`, `"secret to their success"`, `"what winners do"` |
| Berkson / selection | draft combine correlations among drafted players; `"among first-round picks"` |
| Simpson's paradox | `"better in every"` split; home/road or by-opponent splits that reverse overall |
| Sunk cost | `"because of his contract"`, `"too much money to bench"`, `"have to play him"` |
| Goodhart / McNamara | `"time of possession"` as a goal, `"won the stat sheet"`, `"tackles leader"` |
| Ecological fallacy | team-level correlation stated about players: `"teams that run more win more"` |
| Composition | `"best roster on paper"`, `"superteam"` disappointments |
| Single-stat explanation | `"one stat explains"`, `"one brutal stat"`, `"the only stat that matters"` |

**What the first test searches showed (12/25).** A general web search is noisy and weak on
recency: three of four searches returned nothing from December. Phrase searches inside a site
or a news search work better. First live leads, each still to be opened and read:
- A Sports Illustrated column titled "One brutal stat exposes Titans' mistake parting ways with
  Mike Vrabel" (single-stat explanation; post hoc).
- A Fox Sports piece on the Bears, Patriots and Jaguars reaching the playoffs in "stunning"
  first-year coaching turnarounds (regression to the mean vs coaching; ties to Issue #252's
  upset/keep-coach work and TASKS G).
- University of Missouri knee-tear study (2025) reported as "3.7-fold" and "4.7 times more
  likely" by rest length (relative risk; find the base rate before using it).

## Prompt block for Gemini or ChatGPT

Paste this, fill in the bracket, and send what comes back through the CLAIM button only after
opening each link yourself.

```
Find 5 recent sports articles (last 30 days; [SPORT]) that make this reasoning move:
[FALLACY, e.g. "credits a new coach for a turnaround without asking whether the team
was simply unlucky the year before"].
For each, give: the URL, the outlet, the date, and the one sentence that makes the move,
copied word for word. Do not describe or summarize any article you have not opened.
If you cannot find 5 real ones, give fewer. Never invent a URL or a quote.
```

The assistant can point at an article; it can never be the source of a fact. If a quote it
gives is not in the article word for word, throw the lead away.
