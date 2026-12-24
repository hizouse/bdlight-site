"""V5: keep V1's fitted park inputs, add a correction for the CHANGE in park only (new half factor vs PA-weighted old half factors).
a) fixed share of the swap; b) one lightly penalised 'park change' input whose size is learned walk-forward."""
import sys; sys.path.insert(0, 'scripts')
from park_variants import *
_, _, lg = pd.read_pickle(f'{D}/meta.pkl'); T, st, ms = table(); T = T[T.Y <= 2026].reset_index(drop=True); F = features(T, st, ms, P, h2=False); RES = pd.read_pickle(f'{D}/park_res.pkl')
RES = {k: v for k, v in RES.items() if k in ('V1 current', 'V2 fixed, overall', 'V3 fixed, by side', 'V4b stat by stat, by side')}
def ratio(side):
    o = {}
    for tg in ('OBP', 'SLG'):
        c = tg.lower(); num = 0; tot = 0
        for k in (1, 2, 3):
            tmk = T[f'Team_{k}']; w = T[f'PA_{k}'].fillna(0).values * .75 ** (k - 1) * (tmk.notna() & (tmk != '- - -')).values; num = num + w * half(look(tmk, T.Y - k, T.Bats, c, side)); tot = tot + w
        n = half(look(T.team, T.Y - 1, T.Bats, c, side, True)); ok = (tot > 0) & T.team.notna().values & (T.team != '- - -').values; rel = tot / (tot + 300)      # little MLB history -> little old-park content in the projection
        o[tg] = np.where(ok, 1 + rel * (n / np.where(tot > 0, num / np.maximum(tot, 1), 1) - 1), 1)
    return o
rA, rS = ratio(0), ratio(1)
for s in (.25, .5, .75, 1.0): RES[f'V5 swap x{s}'] = run(T, F, lg, {t: 1 + s * (rA[t] - 1) for t in rA})
RES['V5 swap x0.5, by side'] = run(T, F, lg, {t: 1 + .5 * (rS[t] - 1) for t in rS})
def learned(r, big=30):
    G = {t: F.assign(swap=r[t] - 1) for t in r}; out = None; co = []
    for tg in ('OBP', 'SLG'):
        res = []
        for Y in TESTS:
            tr = ((T.Y >= 2016) & (T.Y < Y) & (T.PA_t >= 1)).values; te = (T.Y == Y).values; w = weights(T, tg).values[tr]; X = G[tg].values.astype(float); mu = np.average(X[tr], axis=0, weights=w); sd = np.sqrt(np.average((X[tr] - mu) ** 2, axis=0, weights=w)) + 1e-9
            Z = (X - mu) / sd; Z[:, -1] *= big; y = (T[tg + '_t'] - T.Y.map(lg[tg.lower()])).values; m = Ridge(alpha=300 * w.mean()).fit(Z[tr], y[tr], sample_weight=w); co.append((tg, Y, m.coef_[-1] * big / sd[-1] / lg[tg.lower()][Y - 1]))
            q = T.loc[te, ['mlbam', 'Y', 'PlayerName', 'team', 'age', 'PA_t', 'OBP_t', 'SLG_t']].copy(); q['my' + tg] = m.predict(Z[te]) + lg[tg.lower()][Y - 1]; res.append(q)
        res = pd.concat(res); out = res if out is None else out.assign(**{'my' + tg: res['my' + tg].values})
    print('learned share of the park change, by test year:', {t: [round(float(c), 2) for a, _, c in co if a == t] for t in ('OBP', 'SLG')}); return attach(out)
RES['V5L swap learned'] = learned(rA); RES['V5L swap learned, by side'] = learned(rS)
pd.to_pickle(RES, f'{D}/park_res.pkl'); T.assign(pull_c=F['c_pull'])[['mlbam', 'Y', 'pull_c', 'Bats']].to_pickle(f'{D}/pull_ctx.pkl')
# season-by-season for team changers
X = pd.read_pickle(f'{D}/park_ctx.pkl'); b = RES['V1 current'].merge(X, on=['mlbam', 'Y']); mv = (b.team != '- - -') & b.Team_1.notna() & (b.Team_1 != '- - -') & (b.team != b.Team_1) & (b.PA_t >= 150)
t = {}
for k in ('V1 current', 'V2 fixed, overall', 'V5 swap x0.5', 'V5 swap x0.75', 'V5L swap learned'):
    e = (RES[k].mySLG - RES[k].SLG_t).values; t[k] = [np.sqrt(np.average((e[(mv & (b.Y == y)).values] - np.average(e[((b.Y == y) & (b.PA_t >= 150)).values], weights=b.PA_t[(b.Y == y) & (b.PA_t >= 150)])) ** 2, weights=b.PA_t[mv & (b.Y == y)])) * 1000 for y in TESTS]
print('changers SLG RMSE by season'); print(pd.DataFrame(t, index=TESTS).round(1).T.to_string())
