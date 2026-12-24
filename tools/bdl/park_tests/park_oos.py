"""Do published factors overstate park effects? Within-hitter slopes across ballparks with same-season vs prior-season (out-of-sample) factors, then K% projections at several strengths."""
import sys, re, io, contextlib; src = open('scripts/k_park.py').read(); cut = src.index('# ---- direct check'); wf = src.index('# ---- walk-forward'); end = src.index("suite(None, 'Full")
exec(src[:cut]); g0 = src[cut:wf]; exec(g0[:g0.index("g = d.groupby")])
d['tb'] = d.events.map({'single': 1, 'double': 2, 'triple': 3, 'home_run': 4}).fillna(0).astype(float); d['ab'] = (~d.events.isin(['walk', 'intent_walk', 'hit_by_pitch', 'sac_fly', 'sac_bunt', 'sac_fly_double_play', 'sac_bunt_double_play', 'catcher_interf', 'truncated_pa'])).astype(float); d['hr'] = (d.events == 'home_run').astype(float); d['ob'] = (d.tb.gt(0) | d.events.isin(['walk', 'intent_walk', 'hit_by_pitch'])).astype(float); d['n'] = 1.0
a = d.groupby(['batter', 'Y', 'tm'])[['n', 'ab', 'so', 'tb', 'hr', 'ob']].sum().reset_index(); a = a[~(((a.tm == 'ATH') & (a.Y == 2025)) | ((a.tm == 'TBR') & (a.Y == 2025)))]; a['id'] = a.groupby(['batter', 'Y']).ngroup(); rng = np.random.default_rng(0)
def slope(v, num, den, lag):
    q = a[a[den] > 0]; x = v.reindex(pd.MultiIndex.from_arrays([q.Y - lag, q.tm])).fillna(1).values - 1; w = q[den].values; y = (q[num] / q[den]).values; id_ = q.id.values; c = lambda z: z - (np.bincount(id_, w * z) / np.maximum(np.bincount(id_, w), 1e-9))[id_]; X, Yy = c(x), c(y)
    # resample ballpark-teams: errors are shared by everyone who hits in a park
    u = pd.DataFrame({'b': q.tm.values, 'a': w * X * Yy, 'c': w * X * X}).groupby('b').sum().values; m = (w * y).sum() / w.sum(); bs = [(lambda t: t[0] / t[1] / m)(u[rng.integers(0, len(u), len(u))].sum(0)) for _ in range(2000)]; return f'{u[:,0].sum()/u[:,1].sum()/m:.2f} ({np.percentile(bs,5):.2f}-{np.percentile(bs,95):.2f})'
fg2 = 1 + 2 * (fg - 1)
print('slope on the full-park factor, 1.0 = applies in full (90% by ballpark)\n  stat      same-season factors      prior-season factors')
for nm, v, n, k in (('Savant SO', PS.so_A, 'so', 'n'), ('FanGraphs SO x2', fg2, 'so', 'n'), ('Savant SLG', PS.slg_A, 'tb', 'ab'), ('Savant HR', PS.hr_A, 'hr', 'n'), ('Savant OBP', PS.obp_A, 'ob', 'n')): print(f'  {nm:16s} {slope(v, n, k, 0):22s} {slope(v, n, k, 1)}')
exec(src[wf:end].replace("SRC = {'Savant': lambda t, y, n=False: half(look(t, y, T.Bats, 'so', 0, n)), 'Savant by side': lambda t, y, n=False: half(look(t, y, T.Bats, 'so', 1, n)), 'FanGraphs': fgl}",
  "SRC = {**{f'Savant share {s}': (lambda t, y, n=False, s=s: half(look(t, y, T.Bats, 'so', 0, n), s)) for s in (.125, .25, .375)}, **{f'FanGraphs x{s}': (lambda t, y, n=False, s=s: 1 + s * (fgl(t, y, n) - 1)) for s in (.5, 1, 1.5)}}; SRC['Savant'] = lambda t, y, n=False: half(look(t, y, T.Bats, 'so', 0, n))"))
suite(None, 'Full BDL inputs, by strength')
