"""Does POP (Cecchini's Power Over Par) beat the H+ Power index at predicting next-season xwOBA, wRC+ and slash stats? Y = 2024, 2025."""
import json, numpy as np, pandas as pd, numpy.linalg as la
RAW = '/home/claude/proj/raw'; parts = []
for Y in (2024, 2025):
    S = pd.read_pickle(f'S{Y}.pkl').join(pd.read_pickle(f'pop_{Y}.pkl')[['damage', 'pullair', 'fbld_ev']])
    nosq = S.Contact.isna(); S.loc[nosq, 'Contact'] = S.zZcon[nosq]; S['H'] = S.Decisions + 2 * S.Contact + 3 * S.Power
    P = S[S.pool == 1]; z = lambda c: (S[c] - P[c].mean()) / P[c].std()
    for c in ('brl', 'damage', 'pullair', 'fbld_ev'): S['z_' + c] = z(c)
    S['POP'] = .3 * S.z_brl + .3 * S.z_damage + .2 * S.z_pullair + .2 * S.z_fbld_ev
    S['POPp'] = S.POP + .1 * S.z_brl.clip(lower=0) ** 2 + .1 * S.z_pullair.clip(lower=0) ** 2
    for c in ('POP', 'POPp'):                       # put POP on the Power index's scale so it can replace Power inside H+
        S[c + '_s'] = (S[c] - S[c][S.pool == 1].mean()) / S[c][S.pool == 1].std() * P.Power.std() + P.Power.mean()
    S['H_POP'] = S.Decisions + 2 * S.Contact + 3 * S.POP_s; S['H_POPp'] = S.Decisions + 2 * S.Contact + 3 * S.POPp_s
    fg = pd.DataFrame(json.load(open(f'{RAW}/fg_bat_{Y+1}.json'))); fg = fg[fg.xMLBAMID.notna()].groupby('xMLBAMID').agg(PA=('PA', 'sum'), wRC=('wRC+', 'first'), OBP=('OBP', 'first'), SLG=('SLG', 'first'), ISO=('ISO', 'first'), AVG=('AVG', 'first'))
    fg.index = fg.index.astype(int); sv = pd.read_csv(f'{RAW}/sv_custom_{Y+1}.csv', encoding='utf-8-sig').set_index('player_id')
    S = S.join(fg.add_prefix('n_')); S['n_xwOBA'] = sv.xwoba; S['Y'] = Y; parts.append(S)
A = pd.concat(parts); N = A[(A.pool == 1) & (A.n_PA >= 300)].dropna(subset=['POP', 'Power', 'n_xwOBA', 'n_wRC']).copy()
print('n', len(N), N.groupby('Y').size().to_dict(), ' r(Power, POP) =', round(np.mean([np.corrcoef(g.Power, g.POP)[0, 1] for _, g in N.groupby('Y')]), 3))
OUT = ['n_xwOBA', 'n_wRC', 'n_AVG', 'n_OBP', 'n_SLG', 'n_ISO']
M = {'Power (H+)': 'Power', 'POP': 'POP', 'POP+ (boost)': 'POPp', 'Barrel% alone': 'z_brl', 'Damage proxy': 'z_damage', 'Pull-air%': 'z_pullair', 'FB/LD EV': 'z_fbld_ev', 'EV90': 'zEV90',
     'H+': 'H', 'H+ w/ POP as Power': 'H_POP', 'H+ w/ POP+': 'H_POPp'}
r = lambda g, x, y: np.corrcoef(g[x], g[y])[0, 1]
T = pd.DataFrame({k: {o.replace('n_', 'next '): np.mean([r(g, v, o) for _, g in N.groupby('Y')]) for o in OUT} for k, v in M.items()}).T
pd.set_option('display.width', 220); print(T.round(3).to_string())
# bootstrap: POP vs Power, H_POP vs H
rng = np.random.default_rng(0); ids = N.reset_index(drop=True)
for o in ('n_xwOBA', 'n_wRC', 'n_SLG', 'n_OBP'):
    w1 = w2 = 0
    for _ in range(1000):
        g = ids.iloc[rng.integers(0, len(ids), len(ids))]
        w1 += np.mean([r(h, 'POP', o) for _, h in g.groupby('Y')]) > np.mean([r(h, 'Power', o) for _, h in g.groupby('Y')])
        w2 += np.mean([r(h, 'H_POP', o) for _, h in g.groupby('Y')]) > np.mean([r(h, 'H', o) for _, h in g.groupby('Y')])
    print(f'{o}: POP beats Power in {w1/10:.0f}% of resamples; H+ with POP beats H+ in {w2/10:.0f}%')
# does anything in POP add beyond H+? partial regression with year dummies
for o in ('n_xwOBA', 'n_wRC', 'n_SLG'):
    for extra in (['z_pullair'], ['z_damage'], ['POP']):
        X = np.column_stack([np.ones(len(N)), N.H, N[extra].values, pd.get_dummies(N.Y, drop_first=True).values.astype(float)]); b, *_ = la.lstsq(X, N[o], rcond=None)
        res = N[o] - X @ b; X0 = np.delete(X, 2, axis=1); b0, *_ = la.lstsq(X0, N[o], rcond=None); res0 = N[o] - X0 @ b0
        print(f'  {o}: + {extra[0]} beyond H+: coef {b[2]:.4f} per SD, RMSE {np.sqrt((res0**2).mean()):.4f} -> {np.sqrt((res**2).mean()):.4f}')
A.to_pickle('A_pop.pkl')
