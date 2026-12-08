#!/usr/bin/env python3
"""Known-answer tests: every estimator must recover a truth we planted.

    python3 scripts/known_answer.py          # run all; exit 1 if any fails
    python3 scripts/known_answer.py -v       # print every measurement

The second half of the editor's 2026-11-30 rule ("simulations as well as
validations of any estimate"). For each estimator in scripts/estimators.py we
simulate a world where we KNOW the answer, run the estimator on it, and check two
things:

  1. It finds the answer (no bias worth a headline).
  2. Its stated uncertainty is honest: a 90% interval holds the truth about
     90 times in 100 -- not 60, not 99.

Each test also runs the mistake we actually made, where we made one, and
requires that the test CATCH it. A check that cannot fail the old bug is not
checking anything.

Runs in seconds, needs no network, and runs every day in the publish workflow.
"""
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, __import__("os").path.dirname(__file__))
import estimators as est  # noqa: E402

VERBOSE = "-v" in sys.argv
RESULTS = []


def check(name, ok, detail):
    RESULTS.append((name, ok, detail))
    if VERBOSE or not ok:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")


def covers(rate, level=0.90, n=None, slack=0.04):
    """Is an observed coverage rate consistent with the nominal level?"""
    return abs(rate - level) <= slack


# ---------------------------------------------------------------------------
def test_season_projection(rng):
    # 4,000 teams; true win rates drawn from the prior; a 21-game start, then the rest.
    prior_w, prior_l = 83, 79
    teams, start = 4000, 21
    p = rng.beta(prior_w, prior_l, teams)
    w0 = rng.binomial(start, p)
    rest = rng.binomial(162 - start, p)
    final = w0 + rest
    proj = np.empty(teams); lo = np.empty(teams); hi = np.empty(teams); wrong = np.empty(teams)
    for i in range(teams):
        r = est.season_projection(prior_w, prior_l, int(w0[i]), int(start - w0[i]))
        proj[i] = r["projected_wins"]; lo[i], hi[i] = r["final_interval"]
        wrong[i] = 162 * r["rate"]                      # Issue #26's slip
    bad = w0 <= 7                                       # starts as bad as the 2026 Mets
    bias_bad = (proj[bad] - final[bad]).mean()
    bias_wrong = (wrong[bad] - final[bad]).mean()
    cov = ((final >= lo) & (final <= hi)).mean()
    check("season projection: unbiased after a bad start", abs(bias_bad) < 1.0,
          f"mean error {bias_bad:+.1f} wins over {bad.sum()} bad starts")
    check("season projection: 90% range holds the final record ~90%", covers(cov),
          f"coverage {cov:.0%}")
    check("season projection: catches the x162 slip", bias_wrong > 2.0,
          f"the old method runs {bias_wrong:+.1f} wins high after a bad start")


def test_gamma_poisson(rng):
    # 3,000 pitchers; true ER-per-inning rates around a 3.6 ERA; a career's innings.
    k = 3000
    lam = rng.gamma(40, 1 / 100, k)                     # mean 0.40 ER/inning
    ip = rng.uniform(60, 600, k)
    er = rng.poisson(lam * ip)
    hits = 0; errs = []
    for i in range(k):
        r = est.gamma_poisson(int(er[i]), float(ip[i]))
        lo, hi = r["interval"]
        hits += lo <= lam[i] <= hi
        errs.append(r["mean"] - lam[i])
    cov = hits / k
    check("gamma-poisson: rate interval holds the true rate ~90%", covers(cov), f"coverage {cov:.0%}")
    check("gamma-poisson: unbiased", abs(np.mean(errs)) * 9 < 0.05,
          f"mean ERA error {np.mean(errs) * 9:+.3f}")


def test_stabilization(rng):
    worst = 0.0
    for true_half, m in ((60, 0.22), (400, 0.25), (900, 0.25)):
        # n* = luck variance per attempt / talent variance, so set the talent
        # spread from the target. (The first version picked the spread by hand,
        # asked for impossible worlds, and failed a correct estimator: the test
        # was wrong, which is why the planted truth must be computed, not typed.)
        sd = np.sqrt(m * (1 - m) / true_half)
        est_list, old = [], []
        for _ in range(40):
            talent = np.clip(rng.normal(m, sd, 500), 0.01, 0.99)
            n = 200
            a = rng.binomial(n, talent) / n
            b = rng.binomial(n, talent) / n
            r = est.stabilization(a, b, n)
            est_list.append(r["n_half"])
            rho = 2 * r["r"] / (1 + r["r"])             # the old supplement's extra step
            old.append(n * (1 / rho - 1))
        med = np.median(est_list)
        worst = max(worst, abs(med / true_half - 1))
        check(f"stabilization: recovers n*={true_half}", abs(med / true_half - 1) < 0.15,
              f"median estimate {med:.0f}")
        check(f"stabilization: catches the halving bug at n*={true_half}",
              np.median(old) < 0.75 * true_half, f"old method gives {np.median(old):.0f}")


def test_phi(rng):
    # Unrelated records on 13 days: how often does each test cry "significant"?
    sims = 3000
    fp_exact = fp_chi2 = 0
    for _ in range(sims):
        x = rng.random(13) < 0.5
        y = rng.random(13) < 0.75
        a = int((x & y).sum()); b = int((x & ~y).sum()); c = int((~x & y).sum()); d = int((~x & ~y).sum())
        r = est.phi_test(a, b, c, d)
        fp_exact += r["p"] < 0.05
        fp_chi2 += r["p_chi2"] < 0.05
    check("phi test: false alarms at or under 5% on small tables", fp_exact / sims <= 0.06,
          f"{fp_exact / sims:.1%} (the raw chi-square cries wolf {fp_chi2 / sims:.1%})")
    r = est.phi_test(1, 2, 9, 1)                        # Issue #24's Mets table
    check("phi test: the Mets table is not significant", r["p"] > 0.05 and not r["chi2_valid"],
          f"phi {r['phi']:+.2f}, exact p {r['p_exact']:.2f}, chi-square p {r['p_chi2']:.3f} (invalid)")


def test_repeat_rate(rng):
    # 2,000 worlds of 300 player pairs with a known season-to-season correlation.
    for rho in (0.15, 0.6):
        hits = 0; est_r = []
        for _ in range(2000):
            x = rng.normal(size=300)
            y = rho * x + np.sqrt(1 - rho ** 2) * rng.normal(size=300)
            r = est.repeat_rate(x, y)
            hits += r["lo"] <= rho <= r["hi"]; est_r.append(r["r"])
        check(f"repeat rate: 95% interval holds rho={rho} ~95%", abs(hits / 2000 - 0.95) <= 0.02,
              f"coverage {hits / 2000:.1%}, mean r {np.mean(est_r):.3f}")


def test_auc(rng):
    # Two normal groups a known distance apart: the true AUC is Phi(d / sqrt 2).
    d = 1.0
    truth = stats.norm.cdf(d / np.sqrt(2))
    vals = [est.auc(np.r_[rng.normal(d, 1, 200), rng.normal(0, 1, 2000)],
                    np.r_[np.ones(200, bool), np.zeros(2000, bool)]) for _ in range(300)]
    check("auc: recovers a planted separation", abs(np.mean(vals) - truth) < 0.01,
          f"mean {np.mean(vals):.3f} vs truth {truth:.3f}")
    # Positives hold the five LOWEST scores: auc 0, and 1 - auc = 1 when lower is better
    # (fewer interceptions). Getting the direction wrong is Issue #1's error in a new coat.
    low = est.auc(np.arange(10.0), np.r_[np.ones(5, bool), np.zeros(5, bool)])
    check("auc: direction is explicit (lower-is-better reads as 1 - auc)", low == 0.0 and 1 - low == 1.0,
          f"auc {low:.2f} when the positives hold the lowest scores")


def test_normal_update(rng):
    # Plant an effect drawn from the prior, observe it through noise: the posterior
    # interval must hold the planted effect about as often as it claims.
    hits = 0
    for _ in range(4000):
        truth = rng.normal(0, 3)
        obs = rng.normal(truth, 5.8)
        r = est.normal_update(0, 3, obs, 5.8, level=0.90)
        hits += r["lo"] <= truth <= r["hi"]
    check("normal update: 90% posterior range holds the planted effect ~90%",
          covers(hits / 4000), f"coverage {hits / 4000:.1%}")
    r = est.normal_update(0, 3, -6.75, 5.8)
    check("normal update: weights by precision (data weight 9/(9+33.6))",
          abs(r["data_weight"] - 9 / (9 + 5.8 ** 2)) < 1e-9, f"weight {r['data_weight']:.3f}")


def test_wins_at_most(rng):
    probs = [0.44, 0.46, 0.23, 0.21, 0.68, 0.54, 0.64, 0.68]
    sim = (rng.random((200000, 8)) < probs).sum(1)
    exact = est.wins_at_most(probs, 1)
    check("wins at most: matches simulation", abs(exact - (sim <= 1).mean()) < 0.004,
          f"exact {exact:.4f} vs sim {(sim <= 1).mean():.4f}")


def test_cfp_paths(rng):
    # Every game a coin flip: each bracket is 1/2048, a bye team wins it all 1 time in 8
    # (three wins), a first-round team 1 in 16 (four), and there are exactly 36 title games.
    import cfp_paths
    S = cfp_paths.summarize(lambda a, b, home=0: 0.5)
    champ = S["reach"]
    ok = (S["n_brackets"] == 2048 and len(S["finals"]) == 36
          and all(abs(champ[t][3] - 1 / 8) < 1e-12 for t in cfp_paths.SEEDS[:4])
          and all(abs(champ[t][3] - 1 / 16) < 1e-12 for t in cfp_paths.SEEDS[4:])
          and abs(S["best_bracket"] - 1 / 2048) < 1e-15)
    check("cfp paths: coin-flip bracket gives 1/8 and 1/16 champions, 36 finals", ok,
          f"{S['n_brackets']} brackets, {len(S['finals'])} finals")


def test_record_ratings(rng):
    # Plant team strengths and a 3-point home edge, play a lopsided schedule (weak teams meet
    # weak teams), and require SRS to recover the strengths better than raw margin does and to
    # find the home edge. That is the whole case for adjusting for schedule.
    import cfb_record_ratings as R
    hits_srs, hits_raw, homes = [], [], []
    for _ in range(40):
        n = 40
        true = np.sort(rng.normal(0, 10, n))
        games = []
        for i in range(n):
            for j in rng.choice(np.arange(max(0, i - 8), min(n, i + 8)), 12):
                if i != j:
                    m = true[i] - true[j] + 3 + rng.normal(0, 14)
                    games.append(dict(home=f"T{i}", away=f"T{j}", hp=round(max(m, 0)) + 20, ap=round(max(-m, 0)) + 20,
                                      neutral=False, hc="fbs", ac="fbs"))
        r, h = R.season_ratings(games)
        est = np.array([r[f"T{i}"]["srs"] for i in range(n)]); raw = np.array([r[f"T{i}"]["mov"] for i in range(n)])
        hits_srs.append(np.corrcoef(est, true)[0, 1]); hits_raw.append(np.corrcoef(raw, true)[0, 1]); homes.append(h)
    check("record ratings: SRS recovers planted strengths better than raw margin",
          np.mean(hits_srs) > np.mean(hits_raw) + 0.05, f"r {np.mean(hits_srs):.2f} vs raw {np.mean(hits_raw):.2f}")
    check("record ratings: finds the planted 3-point home edge", abs(np.mean(homes) - 3) < 0.6,
          f"home {np.mean(homes):.2f}")


def main():
    rng = np.random.default_rng(20261130)
    for t in (test_season_projection, test_gamma_poisson, test_stabilization, test_phi,
              test_repeat_rate, test_auc, test_normal_update, test_wins_at_most,
              test_cfp_paths, test_record_ratings):
        t(rng)
    bad = [r for r in RESULTS if not r[1]]
    print(f"known-answer tests: {len(RESULTS) - len(bad)} of {len(RESULTS)} passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
