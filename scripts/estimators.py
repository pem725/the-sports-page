#!/usr/bin/env python3
"""The paper's estimators, in one place, each one proven by scripts/known_answer.py.

The editor, 2026-11-30: "if we don't have a built-in mechanism for doing
simulations as well as validations of any estimate, well, I think then we're
severely off." The week before, four published numbers turned out wrong, and none
of them needed new data to catch. Each was a method that had never been run
against a case where the right answer was known:

  - a season projection that multiplied the rate by all 162 games, re-counting
    the 21 already played (Issue #26: printed 80-82, right answer about 76);
  - a recovery probability read backwards (Issue #1);
  - a chi-square p-value on a table too small for it (Issue #24: p = 0.11, not
    under 0.05);
  - a stabilization formula that returned half the right sample size (Issue #32's
    supplement).

So: a piece that estimates something calls a function here, and every function
here has a known-answer test. A receipt (scripts/check_receipts.py) then proves
the number printed is the number the function returned.

Keep these small, plain and dependency-light (numpy, scipy).
"""
import math

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# Season projection: Beta-Binomial, wins already banked plus wins still to come
# ---------------------------------------------------------------------------
def season_projection(prior_wins, prior_losses, wins, losses, games=162, level=0.90):
    """Project a final win total from a preseason prior and the record so far.

    prior_wins, prior_losses: the preseason projection as a Beta prior
        (e.g. 83, 79 for an 83-win projection weighted as one season of evidence).
    wins, losses: the record so far. THESE ARE BANKED: they are added to the
        projection, never re-estimated. (Issue #26 forgot that.)

    Returns a dict:
      rate                posterior mean win rate for the games left
      projected_wins      banked wins + rate x games left
      rate_interval       (lo, hi) final wins from rate uncertainty alone
      final_interval      (lo, hi) final wins including game-to-game luck
    """
    a = prior_wins + wins
    b = prior_losses + losses
    left = games - wins - losses
    if left < 0:
        raise ValueError("more games played than in the season")
    rate = a / (a + b)
    tail = (1 - level) / 2
    lo_r, hi_r = stats.beta.ppf([tail, 1 - tail], a, b)
    lo_f, hi_f = stats.betabinom.ppf([tail, 1 - tail], left, a, b)
    return {
        "rate": rate,
        "projected_wins": wins + rate * left,
        "rate_interval": (wins + lo_r * left, wins + hi_r * left),
        "final_interval": (wins + lo_f, wins + hi_f),
    }


# ---------------------------------------------------------------------------
# Gamma-Poisson: a rate per unit of exposure (earned runs per inning, goals per game)
# ---------------------------------------------------------------------------
def gamma_poisson(events, exposure, prior_shape=0.1, prior_rate=0.1, level=0.90):
    """Posterior for a Poisson rate. House prior Gamma(0.1, 0.1).

    events: e.g. career earned runs. exposure: e.g. career innings.
    Returns shape, rate, mean, and a credible interval for the rate.
    Multiply by 9 for an ERA.
    """
    shape = prior_shape + events
    rate = prior_rate + exposure
    tail = (1 - level) / 2
    lo, hi = stats.gamma.ppf([tail, 1 - tail], shape, scale=1 / rate)
    return {"shape": shape, "rate": rate, "mean": shape / rate, "interval": (lo, hi)}


# ---------------------------------------------------------------------------
# Stabilization: split-half reliability -> sample sizes
# ---------------------------------------------------------------------------
def stabilization(first_half, second_half, n_per_half):
    """Split-half reliability and the sample sizes it implies.

    first_half, second_half: one rate per player, from odd and even attempts.
    n_per_half: attempts in each half (the same for every player).

    Returns r (reliability of an n_per_half sample), n_half (where reliability
    is 0.5: half ability, half luck) and n_70 (where it is 0.7, the convention
    behind published "stabilizes at" numbers). The split-half r IS the
    reliability at n_per_half; no Spearman-Brown step belongs here. (The old
    supplement code applied one and returned half the right answer.)
    """
    r, _ = stats.pearsonr(first_half, second_half)
    if r <= 0:
        return {"r": r, "n_half": math.inf, "n_70": math.inf}
    n_half = n_per_half * (1 - r) / r
    return {"r": r, "n_half": n_half, "n_70": n_half * 0.7 / 0.3}


def shrink_toward_league(observed, league, n, n_half):
    """Best estimate of true talent after n attempts: weight r = n / (n + n_half)."""
    w = n / (n + n_half)
    return w * observed + (1 - w) * league


# ---------------------------------------------------------------------------
# Two yes/no records: phi, and the right test for the table's size
# ---------------------------------------------------------------------------
def phi_test(a, b, c, d):
    """Phi coefficient for a 2x2 table [[a, b], [c, d]] and its p-value.

    The chi-square test is only trusted when every cell expects at least 5;
    otherwise Fisher's exact test is the answer. (Issue #24 reported a
    chi-square p < 0.05 on a table with a cell expecting 0.7; exact p = 0.11.)
    """
    n = a + b + c + d
    den = math.sqrt((a + b) * (c + d) * (a + c) * (b + d))
    phi = (a * d - b * c) / den if den else 0.0
    expected = np.outer([a + b, c + d], [a + c, b + d]) / n if n else np.zeros((2, 2))
    chi2_ok = bool(n) and expected.min() >= 5
    p_exact = stats.fisher_exact([[a, b], [c, d]])[1]
    p_chi2 = stats.chi2.sf(n * phi * phi, 1) if n else 1.0
    return {"phi": phi, "p": p_chi2 if chi2_ok else p_exact, "p_exact": p_exact,
            "p_chi2": p_chi2, "chi2_valid": chi2_ok, "min_expected": float(expected.min())}


def best_of_k_null(k, n_days, p_up, sims=20000, seed=1):
    """What pure noise gives when you test k unrelated teams and keep the best |phi|.

    Returns the average best |phi| and a function-free sample array, so a piece
    can say how often noise alone reaches a given value.
    """
    rng = np.random.default_rng(seed)
    up = rng.random((sims, k, n_days)) < p_up
    win = rng.random((sims, k, n_days)) < 0.5
    a = (win & up).sum(-1); b = (win & ~up).sum(-1)
    c = (~win & up).sum(-1); d = (~win & ~up).sum(-1)
    den = np.sqrt((a + b) * (c + d) * (a + c) * (b + d))
    phi = np.where(den > 0, (a * d - b * c) / np.where(den > 0, den, 1), 0.0)
    return np.abs(phi).max(-1)


# ---------------------------------------------------------------------------
# What repeats: the same player's stat in two seasons in a row
# ---------------------------------------------------------------------------
def repeat_rate(this_year, next_year, level=0.95):
    """Pearson r between paired seasons, with a Fisher-z interval.

    The "What Repeats" series reads r as the share of a player's gap from
    average that he keeps next season: .8 is mostly the player, .2 mostly the
    season. The interval covers chance only, not a change in the game.
    """
    x = np.asarray(this_year, float); y = np.asarray(next_year, float)
    ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
    n = len(x)
    r = float(np.corrcoef(x, y)[0, 1])
    z = math.atanh(r); se = 1 / math.sqrt(n - 3); q = stats.norm.ppf(0.5 + level / 2)
    return {"r": r, "lo": math.tanh(z - q * se), "hi": math.tanh(z + q * se), "n": n}


def auc(scores, labels):
    """Area under the ROC curve: the chance a random positive outscores a random
    negative (ties count half). "Sort an All-Pro and a non-All-Pro by yards, and
    the All-Pro comes out ahead 98 times in 100" is auc = .98.
    """
    s = np.asarray(scores, float); y = np.asarray(labels, bool)
    ok = ~np.isnan(s); s, y = s[ok], y[ok]
    r = stats.rankdata(s)
    n1 = y.sum(); n0 = (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


# ---------------------------------------------------------------------------
# Updating a belief: normal prior, normal data (the bye-week piece)
# ---------------------------------------------------------------------------
def normal_update(prior_mean, prior_sd, data_mean, data_se, level=0.95):
    """Posterior for an effect when the prior and the data are both normal.

    Each source is weighted by its precision (1 / sd squared), so a tight prior
    barely moves for a noisy sample and a loose one follows the data. Returns the
    posterior mean and sd, the interval, and the share of the weight the data got.
    """
    wp, wd = 1 / prior_sd ** 2, 1 / data_se ** 2
    mean = (wp * prior_mean + wd * data_mean) / (wp + wd)
    sd = math.sqrt(1 / (wp + wd))
    q = stats.norm.ppf(0.5 + level / 2)
    return {"mean": mean, "sd": sd, "lo": mean - q * sd, "hi": mean + q * sd,
            "data_weight": wd / (wp + wd)}


def wins_at_most(probs, k):
    """Chance of k or fewer wins from games with these separate win chances
    (the Poisson-binomial), by exact convolution."""
    dist = np.array([1.0])
    for p in probs:
        dist = np.convolve(dist, [1 - p, p])
    return float(dist[:k + 1].sum())
