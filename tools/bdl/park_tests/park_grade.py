import sys; sys.path.insert(0, 'scripts')
from model import *
RES = pd.read_pickle(f'{D}/park_res.pkl'); X = pd.read_pickle(f'{D}/park_ctx.pkl'); K = list(RES); base = RES[K[0]].merge(X, on=['mlbam', 'Y'])
single = base.team.notna() & (base.team != '- - -') & base.Team_1.notna() & (base.Team_1 != '- - -'); mv = single & (base.team != base.Team_1); pa = base.PA_t
g = base.g_slg.abs(); SUB = {'400+ PA regulars': pa >= 400, '150+ PA': pa >= 150, 'Team changers, 150+ PA': mv & (pa >= 150), 'Changers, big park change': mv & (pa >= 150) & (base.d_slg.abs() >= .02), 'Lopsided park for his side': single & (pa >= 150) & (g >= base[single & (pa >= 150)].g_slg.abs().quantile(.8)), 'Extreme parks (stayers)': single & ~mv & (pa >= 150) & ((base.m_slg - 1).abs() >= .06)}
def errs(R, t): e = (R['my' + t] - R[t + '_t']); return e
rng = np.random.default_rng(1); rows = []
for lab, m in SUB.items():
    m = m.values & base.steamerOBP.notna().values; ii = np.where(m)[0]; Y = base.Y.values[ii]; w = pa.values[ii]; E = {}
    for k in K + ['Steamer']:
        for t in ('OBP', 'SLG'):
            R = RES[k].merge(X[['mlbam', 'Y']], on=['mlbam', 'Y']) if k != 'Steamer' else base; e = ((R['my' + t] if k != 'Steamer' else R['steamer' + t]) - base[t + '_t']).values
            full = (pa >= 150).values & base.steamerOBP.notna().values; mu = {y: np.average(e[full & (base.Y.values == y)], weights=pa.values[full & (base.Y.values == y)]) for y in set(Y)}; E[k, t] = e[ii] - np.array([mu[y] for y in Y])
    B = [rng.integers(0, len(ii), len(ii)) for _ in range(2000)]
    for k in K + ['Steamer']:
        r = {'group': lab, 'n': len(ii), 'version': k}
        for t in ('OBP', 'SLG'):
            r[t] = np.sqrt(np.average(E[k, t] ** 2, weights=w)) * 1000; d = w * (E[k, t] ** 2 - E[K[0], t] ** 2); r[t + ' win%'] = np.nan if k == K[0] else 100 * np.mean([d[b].sum() < 0 for b in B])
        rows.append(r)
O = pd.DataFrame(rows); pd.set_option('display.width', 200)
for lab in SUB: print(f'\n{lab} (n={O[O.group == lab].n.iloc[0]})'); print(O[O.group == lab].drop(columns=['group', 'n']).round({'OBP': 2, 'SLG': 2, 'OBP win%': 0, 'SLG win%': 0}).to_string(index=False))
O.to_csv('out/park_variants.csv', index=False)
