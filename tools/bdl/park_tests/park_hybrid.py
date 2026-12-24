import sys; sys.path.insert(0, 'scripts')
from park_variants import *
_, _, lg = pd.read_pickle(f'{D}/meta.pkl'); T, st, ms = table(); T = T[T.Y <= 2026].reset_index(drop=True); F = features(T, st, ms, P, h2=False); RES = pd.read_pickle(f'{D}/park_res.pkl'); key = ['mlbam', 'Y']
v1, v2 = RES['V1 current'].reset_index(drop=True), RES['V2 fixed, overall'].reset_index(drop=True); c = v1[key].merge(T[key + ['Team_1', 'Bats', 'PA_1']], on=key, how='left')
one = (v1.team.notna() & (v1.team != '- - -') & c.Team_1.notna() & (c.Team_1 != '- - -')).values; mv = one & (v1.team != c.Team_1).values; nopr = v1.team.notna().values & c.Team_1.isna().values
# site practice: V1 as if he stayed with last year's team, then a full half-park swap
G = F.copy(); s1 = (T.team.notna() & (T.team != '- - -') & T.Team_1.notna() & (T.Team_1 != '- - -') & (T.team != T.Team_1)).values
for q in ('obp', 'slg', 'hr'): G.loc[s1, f'pf_{q}_new'] = (look(T.Team_1, T.Y - 1, T.Bats, q, 0, True)[s1] - 1) / 2
out = []
for Y in TESTS:
    tr = ((T.Y >= 2016) & (T.Y < Y) & (T.PA_t >= 1)).values; te = (T.Y == Y).values; r = T.loc[te, key].copy()
    for tg in ('OBP', 'SLG'):
        L = lg[tg.lower()]; w = weights(T, tg).values; y = T[tg + '_t'].values - T.Y.map(L).values; sw = half(look(T.team, T.Y - 1, T.Bats, tg.lower(), 0, True)) / half(look(T.Team_1, T.Y - 1, T.Bats, tg.lower(), 0, True))
        r['my' + tg] = (Model(**KW).fit(F[tr], y[tr], w[tr]).predict(G[te]) + L[Y - 1]) * np.where(s1, sw, 1)[te]
    out.append(r)
site = v1.drop(columns=['myOBP', 'mySLG']).merge(pd.concat(out), on=key, how='left'); hyb = v1.copy(); a = v1.copy()
for t in ('myOBP', 'mySLG'): hyb.loc[mv, t] = v2.loc[mv, t]
V = {'V1 current': v1, 'V2 fixed': v2, 'Hybrid: V2 for changers': hyb, 'Site: V1 on old team + full swap': site}
cs = lambda y: set(); col = ((v1.team == 'COL') | (c.Team_1 == 'COL')).values; pa = v1.PA_t.fillna(0).values; st_ = v1.steamerOBP.notna().values
SUB = {'All 400+ PA': pa >= 400, 'All 150+ PA': pa >= 150, 'Team changers 150+': mv & (pa >= 150), 'Changers, no Rockies': mv & ~col & (pa >= 150), 'No MLB time prior year, 150+': nopr & (pa >= 150)}
rng = np.random.default_rng(3); mu = {}
for lab, m in SUB.items():
    ii = np.where(m & st_)[0]; w = pa[ii]; print(f'\n{lab} (n={len(ii)})'); B = [rng.integers(0, len(ii), len(ii)) for _ in range(2000)]; E = {}
    for k, R in {**V, 'Steamer': None}.items():
        s = f'  {k:34s}'
        for t in ('OBP', 'SLG'):
            e = ((R['my' + t] if R is not None else v1['steamer' + t]) - v1[t + '_t']).values; f = (pa >= 150) & st_; bias = {y: np.average(e[f & (v1.Y.values == y)], weights=pa[f & (v1.Y.values == y)]) for y in TESTS}; e = e[ii] - np.array([bias[y] for y in v1.Y.values[ii]]); E[k, t] = e
            d = w * (e ** 2 - E['V1 current', t] ** 2); s += f"{t} {np.sqrt(np.average(e**2, weights=w))*1000:6.2f}" + (f" (beats V1 {100*np.mean([d[b].sum() < 0 for b in B]):3.0f}%)   " if k != 'V1 current' else ' ' * 19)
        print(s)
pd.to_pickle(hyb, f'{D}/R_hybrid.pkl')
q = v1[mv].assign(d=(hyb.mySLG - v1.mySLG)[mv] * 1000, do=(hyb.myOBP - v1.myOBP)[mv] * 1000); print('\nchange for changers (pts): SLG mean abs %.1f max %.1f; OBP mean abs %.1f max %.1f' % (q.d.abs().mean(), q.d.abs().max(), q.do.abs().mean(), q.do.abs().max()))
