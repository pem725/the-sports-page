"""Does roster continuity predict beating expectations? (editor's cohesion thesis, 2026-12-30)

Outcome: scoring margin per game in season Y (FBS vs FBS, data/cfbpoints/team_seasons.json).
Expectation built before kickoff: last season's margin + recruited talent (4-class mean of
247 points, data/cfb-recruiting.csv). Continuity: CFBD returning production (share of last
year's offensive PPA, and of usage), cached in ~/.cache/sports-page/cfbd/returning/.
Question: does continuity add anything once you know last year and the talent?
Ranges: 2,000 bootstrap draws resampling whole teams. Out of sample: leave one season out."""
import json, csv, os, numpy as np
R = os.path.expanduser('~/.cache/sports-page/cfbd/returning/')
ts = {(r['team'], r['season']): r for r in json.load(open('data/cfbpoints/team_seasons.json'))['CFB']}
rec = {}
for r in csv.DictReader(open('data/cfb-recruiting.csv')): rec[(r['team'], int(r['year']))] = float(r['points'])
rows = []
for y in range(2016, 2026):
    for t in json.load(open(f'{R}{y}.json')):
        k, kp = (t['team'], y), (t['team'], y - 1)
        cls = [rec.get((t['team'], y - i)) for i in range(4)]
        if k in ts and kp in ts and None not in cls and t['percentPPA'] is not None and ts[k]['g'] >= 6:
            rows.append(dict(team=t['team'], y=y, m=ts[k]['margin'], prev=ts[kp]['margin'], tal=np.mean(cls),
                             ret=t['percentPPA'], use=t['usage'], qb=t['percentPassingPPA']))
X = lambda rs, f: np.array([[1] + [r[c] for c in f] for r in rs])
def fit(rs, f):
    A, b = X(rs, f), np.array([r['m'] for r in rs]); return np.linalg.lstsq(A, b, rcond=None)[0]
def z(rs):  # standardize predictors within the sample so coefficients read as points per 1 SD
    out = []
    for c in ('prev', 'tal', 'ret', 'use', 'qb'):
        v = np.array([r[c] for r in rs]); mu, sd = v.mean(), v.std()
        for r, x in zip(rs, v): r['z' + c] = (x - mu) / sd
    return rs
rows = z(rows)
base, full = ['zprev', 'ztal'], ['zprev', 'ztal', 'zret']
inter = ['zprev', 'ztal', 'zret', 'pxr']
for r in rows: r['pxr'] = r['zprev'] * r['zret']
def oos(f, rs):
    err = []
    for y in range(2016, 2026):
        tr, te = [r for r in rs if r['y'] != y], [r for r in rs if r['y'] == y]
        b = fit(tr, f); err += list(X(te, f) @ b - np.array([r['m'] for r in te]))
    return float(np.sqrt(np.mean(np.square(err))))
teams = sorted({r['team'] for r in rows}); by = {t: [r for r in rows if r['team'] == t] for t in teams}
rng = np.random.default_rng(20261230); boots = []
for _ in range(2000):
    s = [r for t in rng.choice(teams, len(teams)) for r in by[t]]; boots.append(np.r_[fit(s, inter), fit(s, full)])
boots = np.array(boots); ci = lambda j: [round(float(np.percentile(boots[:, j], q)), 2) for q in (2.5, 97.5)]
# Raw split: teams returning the most vs least, against what the base model expected
b0 = fit(rows, base); res = np.array([r['m'] for r in rows]) - X(rows, base) @ b0
ret = np.array([r['ret'] for r in rows]); q = np.quantile(ret, [.2, .8])
def grp(mask):
    v = res[mask]; bs = [rng.choice(v, len(v)).mean() for _ in range(2000)]
    return dict(n=int(mask.sum()), beat_by=round(float(v.mean()), 1), ci=[round(float(np.percentile(bs, p)), 1) for p in (2.5, 97.5)])
no20 = [r for r in rows if r['y'] != 2020]
out = dict(
    n_team_seasons=len(rows), seasons='2016-2025',
    base_coefs_pts_per_sd=dict(zip(['const'] + base, np.round(b0, 2).tolist())),
    full_coefs=dict(zip(['const'] + full, np.round(fit(rows, full), 2).tolist())), ret_ci=ci(8),
    interaction_coefs=dict(zip(['const'] + inter, np.round(fit(rows, inter), 2).tolist())), pxr_ci=ci(4), ret_in_inter_ci=ci(3),
    oos_rmse=dict(prev_only=oos(['zprev'], rows), base=oos(base, rows), plus_ret=oos(full, rows), plus_inter=oos(inter, rows)),
    without_2020=dict(full=np.round(fit(no20, full), 2).tolist()),
    usage_instead=np.round(fit(rows, ['zprev', 'ztal', 'zuse']), 2).tolist(),
    qb_instead=np.round(fit(rows, ['zprev', 'ztal', 'zqb']), 2).tolist(),
    top20_returning=grp(ret >= q[1]), bottom20_returning=grp(ret <= q[0]),
    cuts=[round(float(x), 2) for x in q], sd_ret=round(float(ret.std()), 3),
    sd_margin=round(float(np.std([r['m'] for r in rows])), 1))
json.dump(out, open('research/cohesion/results.json', 'w'), indent=1); print(json.dumps(out, indent=1))
