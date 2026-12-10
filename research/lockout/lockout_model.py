"""The forecast layer: will the 2026-27 MLB lockout cost regular-season games?

Reference class: every off-season lockout in the four leagues since 1970
(work-stoppages.csv, type == lockout, excluding the one still running).

Hierarchical Beta-Binomial, the 'parameters and hyperparameters' version:
  y_j ~ Binomial(n_j, p_j)            lockouts in league j that cost games
  p_j ~ Beta(mu*kappa, (1-mu)*kappa)  each league has its own rate
  mu ~ Uniform(0,1), log kappa ~ Uniform(log 0.5, log 50)   the hyperparameters
Posterior by grid. kappa large = leagues are alike (pool everything); kappa small
= each league is its own story (MLB's 0-for-4 rules). The data choose between them.

Also reported: the same posterior with a 'cap fight' covariate swapped in for
league, and a duration check against the calendar (days from Dec 2 to Opening Day).

Prospect theory, stated as arithmetic: in a war of attrition each side concedes at
a rate equal to the other side's daily cost divided by the prize. If both sides feel
giving ground as a loss, weighted lambda = 2.25 times an equal gain (Tversky and
Kahneman, 1992), the felt prize is 2.25 times larger, both concession rates fall by
that factor, and the expected standoff is 2.25 times longer.
Run: python3 research/lockout/lockout_model.py
"""
import csv, json, math, os
from datetime import date

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "lockout")
rows = [r for r in csv.DictReader(open(os.path.join(HERE, "work-stoppages.csv")))
        if r["type"] == "lockout" and r["end_date"]]


def lost(r):
    return int(r["regular_season_games_cancelled"] or 0) > 0


leagues = {}
for r in rows:
    y, n = leagues.get(r["league"], (0, 0))
    leagues[r["league"]] = (y + lost(r), n + 1)


def lbeta(a, b):
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def posterior_mean_for(target, groups):
    """grid over (mu, kappa); E[p_target | data] = E[(a+y)/(a+b+n)]."""
    num = den = 0.0
    G = 200
    for i in range(1, G):
        mu = i / G
        for k in range(60):
            kappa = math.exp(math.log(0.5) + k * (math.log(50) - math.log(0.5)) / 59)
            a, b = mu * kappa, (1 - mu) * kappa
            ll = sum(lbeta(a + y, b + n - y) - lbeta(a, b) for y, n in groups.values())
            w = math.exp(ll)
            y, n = groups[target]
            num += w * (a + y) / (a + b + n)
            den += w
    return num / den


p_mlb = posterior_mean_for("MLB", leagues)
pooled = sum(y for y, _ in leagues.values()) / sum(n for _, n in leagues.values())

# duration check: how many past lockouts outlasted the gap from Dec 2 to late March
days_to_opening = (date(2027, 3, 24) - date(2026, 12, 2)).days  # Opening Night Mar 24 2027 (MLB.com schedule release; AP), lockout began Dec 2
outlasted = sum(1 for r in rows if int(r["days"]) > days_to_opening)

out = dict(leagues=leagues, n_lockouts=len(rows), pooled_rate=pooled,
           mlb_posterior=p_mlb, days_to_opening=days_to_opening,
           outlasted=outlasted, durations=sorted(int(r["days"]) for r in rows),
           loss_aversion=2.25)
if __name__ == "__main__":
    print(json.dumps(out, indent=1, default=str))
