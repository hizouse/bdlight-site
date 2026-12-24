"""Do extreme-pull and extreme non-pull hitters respond differently to parks? PA-level, 2021-25, compared within hitter-season.
slope = change in the outcome per 1.00 of park factor, divided by the league rate: 1.0 = the factor applies in full, >1 = more affected."""
import glob, numpy as np, pandas as pd
rows = []
for y in range(2021, 2026):
    for f in sorted(glob.glob(f'/home/claude/hplus/sc/{y}_*.pkl')):
        d = pd.read_pickle(f)[['game_pk', 'at_bat_number', 'pitch_number', 'game_type', 'batter', 'stand', 'home_team', 'events', 'type', 'bb_type', 'hc_x', 'hc_y', 'woba_value', 'woba_denom']]; d = d[(d.game_type == 'R') & d.events.notna() & (d.events != '')]; rows.append(d.assign(Y=y))
d = pd.concat(rows, ignore_index=True).drop_duplicates(['game_pk', 'at_bat_number']); TB = {'single': 1, 'double': 2, 'triple': 3, 'home_run': 4}
d['tb'] = d.events.map(TB).fillna(0).astype(float); d['hr'] = (d.events == 'home_run').astype(float); non = d.events.isin(['walk', 'intent_walk', 'hit_by_pitch', 'sac_fly', 'sac_bunt', 'sac_fly_double_play', 'sac_bunt_double_play', 'catcher_interf', 'truncated_pa']); d['ab'] = (~non).astype(float); d['ob'] = (d.tb.gt(0) | d.events.isin(['walk', 'intent_walk', 'hit_by_pitch'])).astype(float)
x = d[d.hc_x.notna() & (d.type == 'X')]; sa = np.degrees(np.arctan2(x.hc_x.astype(float) - 125.42, 198.27 - x.hc_y.astype(float))); sa = np.where(x.stand == 'L', -sa, sa); x = x.assign(pull=(sa < -15).astype(float), air=x.bb_type.isin(['fly_ball', 'line_drive']).astype(float)); x['pa_'] = x.pull * x.air
g = x.groupby(['batter', 'Y']).agg(bbe=('pull', 'size'), pull=('pull', 'mean'), air=('air', 'sum'), pa_=('pa_', 'sum')).reset_index(); g['pullair'] = g.pa_ / g.air
PA = d.groupby(['batter', 'Y']).size().rename('PA').reset_index(); g = g.merge(PA, on=['batter', 'Y']); g = g[g.PA >= 300]
TM = {'AZ': 'ARI', 'CWS': 'CHW', 'KC': 'KCR', 'SD': 'SDP', 'SF': 'SFG', 'TB': 'TBR', 'WSH': 'WSN', 'OAK': 'ATH'}; W = pd.read_pickle('data/pf_side.pkl').drop_duplicates(['pfyear', 'Team']); d['tm'] = d.home_team.replace(TM)
L = W.melt(['pfyear', 'Team'], [f'{c}_{s}' for c in ('slg', 'hr', 'obp') for s in 'LR']); L[['c', 'stand']] = L.variable.str.split('_', expand=True); L = L.pivot_table(index=['pfyear', 'Team', 'stand'], columns='c', values='value').reset_index().rename(columns={'pfyear': 'Y', 'Team': 'tm', 'slg': 'f_slg', 'hr': 'f_hr', 'obp': 'f_obp'})
a = d.groupby(['batter', 'Y', 'stand', 'tm']).agg(n=('tb', 'size'), ab=('ab', 'sum'), tb=('tb', 'sum'), hr=('hr', 'sum'), ob=('ob', 'sum')).reset_index().merge(L, on=['Y', 'tm', 'stand']).merge(g, on=['batter', 'Y']); a['id'] = a.groupby(['batter', 'Y', 'stand']).ngroup()
print('hitter-seasons', len(g), 'PA', int(a.n.sum()), 'unmatched teams', sorted(set(d.tm) - set(L.tm)))
O = {'SLG': ('tb', 'ab', 'f_slg'), 'HR/PA': ('hr', 'n', 'f_hr'), 'On-base': ('ob', 'n', 'f_obp')}
def suff(q, k):          # within hitter-season sums, so hitters can be resampled quickly
    num, den, f = O[k]; q = q[q[den] > 0]; w = q[den].values; y = (q[num] / q[den]).values; z = q[f].values - 1; i = q.id.values; W_ = np.bincount(i, w); mz = np.bincount(i, w * z) / np.maximum(W_, 1e-9); my = np.bincount(i, w * y) / np.maximum(W_, 1e-9); zz = z - mz[i]; s = pd.DataFrame({'b': q.batter.values, 'zy': w * zz * (y - my[i]), 'zz': w * zz * zz}).groupby('b').sum(); return s, (w * y).sum() / w.sum()
rng = np.random.default_rng(0)
def est(q, k):
    s, m = suff(q, k); r = lambda t: t.zy.sum() / t.zz.sum() / m; v = s.values; bs = []
    for _ in range(1000): t = v[rng.integers(0, len(v), len(v))].sum(0); bs.append(t[0] / t[1] / m)
    return r(s), np.array(bs)
for meas, nm in (('pull', 'Pull% of all batted balls'), ('pullair', 'Pull% of fly balls + liners')):
    lo, hi = g[meas].quantile([.15, .85]); print(f'\n== {nm}: low <= {lo:.1%}, high >= {hi:.1%} (15% tails)')
    for side in ('all', 'L', 'R'):
        A = a if side == 'all' else a[a.stand == side]; t = {'Extreme non-pull': A[A[meas] <= lo], 'Middle 70%': A[(A[meas] > lo) & (A[meas] < hi)], 'Extreme pull': A[A[meas] >= hi]}
        for k in O:
            e = {q: est(v, k) for q, v in t.items()}; df = e['Extreme pull'][1] - e['Extreme non-pull'][1]
            print(f"  {side:3s} {k:8s} " + '  '.join(f'{q}: {v[0]:5.2f} ({np.percentile(v[1],5):.2f} to {np.percentile(v[1],95):.2f})' for q, v in e.items()) + f"   pull - non-pull {e['Extreme pull'][0]-e['Extreme non-pull'][0]:+.2f} (90% {np.percentile(df,5):+.2f} to {np.percentile(df,95):+.2f})")
    print('  hitter-seasons per group', {q: int(((g[meas] <= lo) if 'non' in q else (g[meas] >= hi) if 'pull' in q else ((g[meas] > lo) & (g[meas] < hi))).sum()) for q in t})
nc = a[a.tm != 'COL']; lo, hi = g.pullair.quantile([.15, .85]); print('\nwithout Coors, fly balls + liners:', {k: [round(est(nc[m], k)[0], 2) for m in (nc.pullair <= lo, (nc.pullair > lo) & (nc.pullair < hi), nc.pullair >= hi)] for k in O})
