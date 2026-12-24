"""Weight this season's first n contacts deserve vs last season's rate, judged on the rest of the season (squared-up per contact and per swing)."""
src = open('squp_rel.py').read(); exec(src[:src.index("def tab(")]); import numpy as np
for lab, den in (('per contact', 'con'), ('per swing', 'comp')):
    q = d[d[den]].sort_values(['Y', 'batter', 'game_date', 'game_pk', 'at_bat_number', 'pitch_number']); q['i'] = q.groupby(['Y', 'batter']).cumcount(); full = q.groupby(['batter', 'Y']).sq.agg(['mean', 'size'])
    for n in (50, 100, 200, 300):
        f = q[q.i < n].groupby(['batter', 'Y']).sq.mean(); rest = q[q.i >= n].groupby(['batter', 'Y']).sq.agg(['mean', 'size']); k = [i for i in rest.index if i[1] > 2024 and (i[0], i[1] - 1) in full.index and full['size'][i[0], i[1] - 1] >= 300 and rest['size'][i] >= 200]; x = pd.DataFrame({'cur': [f[i] for i in k], 'last': [full['mean'][i[0], i[1] - 1] for i in k], 'rest': [rest['mean'][i] for i in k], 'y': [i[1] for i in k]}); x[['cur', 'last', 'rest']] -= x.groupby('y')[['cur', 'last', 'rest']].transform('mean'); a, b = x.cur - x['last'], x.rest - x['last']; w = (a * b).sum() / (a * a).sum(); rng = np.random.default_rng(0); bs = []
        for _ in range(1000): j = rng.integers(0, len(x), len(x)); bs.append((a.values[j] * b.values[j]).sum() / (a.values[j] ** 2).sum())
        print(f'{lab} first {n}: weight {w:.0%} ({np.percentile(bs,5):.0%}-{np.percentile(bs,95):.0%}), n {len(x)}')
g = d[d.con].groupby(['batter', 'Y']).agg(c=('sq', 'size'), days=('game_date', lambda v: (pd.to_datetime(v).max() - pd.to_datetime(v).min()).days)); g = g[g.c >= 500]; print('regulars: contacts per week', round((g.c / g.days * 7).median(), 1))
