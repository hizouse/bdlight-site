"""Re-tune the per-stat year decay / regression constants. Tests on 2022-26 only (published constants saw targets through 2021).
For each test season Y the constants use targets < Y: all earlier seasons, or only the 5 most recent. Plus simple global shifts of the decay."""
import sys; sys.path.insert(0, 'scripts')
from model import *
KW = dict(gbm=False, alpha=300); P0 = json.load(open(f'{D}/stage1.json')); T = pd.read_pickle(f'{D}/T.pkl'); stats, mstats, lg = pd.read_pickle(f'{D}/meta.pkl')
nxt = T[['mlbam', 'Y'] + [f'v_{s}_1' for s in stats] + [f'n_{s}_1' for s in stats]].copy(); nxt['Y'] -= 1; nxt.columns = ['mlbam', 'Y'] + [f't_{s}' for s in stats] + [f'tn_{s}' for s in stats]
XX = T.merge(nxt, on=['mlbam', 'Y'], how='inner'); XX = XX[XX[['PA_1', 'PA_2', 'PA_3']].notna().any(axis=1)]
def tune(lo, hi):
    X = XX[XX.Y.between(lo, hi)]; P = {}
    for s in stats:
        if s in ('batspeed', 'squp', 'blast'): P[s] = P0[s]; continue
        tn = X[f'tn_{s}'].fillna(0).values; t = X[f't_{s}'].fillna(0).values; n1 = X[f'n_{s}_1']; med = np.median(n1[n1 > 0]); best = None
        for d in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
            for cm in (0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1, 1.5, 2.5, 4):
                f, den = comp(X, s, d, cm * med * 3); ok = (tn > 0) & (den > 0); e = np.average((t[ok] - f[ok]) ** 2, weights=tn[ok])
                if best is None or e < best[0]: best = (e, d, cm * med * 3)
        P[s] = dict(d=best[1], c=float(best[2]))
    return P
def shift(f): return {s: dict(d=min(v['d'] * f, 1), c=v['c']) for s, v in P0.items()}
Th = T[T.Y <= 2026].reset_index(drop=True); YS = (2022, 2023, 2024, 2025, 2026)
def wf(PY): return pd.concat([walk(Th, features(Th, stats, mstats, PY(Y), h2=False), lg, (Y,), **KW) for Y in YS])
V = {'Published': wf(lambda Y: P0), 'Re-tuned, all earlier seasons': wf(lambda Y: tune(2016, Y - 1)), 'Re-tuned, last 5 seasons': wf(lambda Y: tune(Y - 5, Y - 1))}
for f in (.6, .8, 1.2): V[f'Decay x{f}'] = wf(lambda Y: shift(f))
rng = np.random.default_rng(2); b = attach(V['Published']); rows = []
for lab, mn in (('400+ PA', 400), ('150+ PA', 150)):
    m = ((b.PA_t >= mn) & b.steamerOBP.notna()).values; w = b.PA_t.values[m]; y = b.Y.values[m]; idx = [rng.integers(0, m.sum(), m.sum()) for _ in range(2000)]; E = {}
    for k, R in V.items():
        assert (R.mlbam.values == b.mlbam.values).all(); r = {'group': lab, 'n': int(m.sum()), 'version': k}
        for t in ('OBP', 'SLG'):
            e = (R['my' + t] - R[t + '_t']).values[m]; e = e - pd.Series(e * w).groupby(y).transform('sum').values / pd.Series(w).groupby(y).transform('sum').values; E[k, t] = e; r[t] = round(np.sqrt(np.average(e ** 2, weights=w)) * 1000, 2)
            d = w * (e ** 2 - E['Published', t] ** 2); r[t + ' win%'] = np.nan if k == 'Published' else round(100 * np.mean([d[i].sum() < 0 for i in idx]))
        rows.append(r)
print(pd.DataFrame(rows).to_string(index=False)); p = tune(2016, 2026); print('decay, published -> tuned on 2016-26:', {s: (P0[s]['d'], p[s]['d']) for s in ('obp', 'slg', 'k', 'bb', 'hr', 'iso', 'xwoba', 'barrel', 'ev90', 'zcontact', 'oswing', 'sprint')}); print('mean decay', np.mean([v['d'] for v in P0.values()]).round(3), np.mean([v['d'] for v in p.values()]).round(3)); json.dump(p, open(f'{D}/stage1_retuned_2026.json', 'w'))
