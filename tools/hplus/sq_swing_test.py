"""H+ Contact score: squared-up per contact (current) vs per swing. Next-season results, Y = 2024, 2025 (2023 bat tracking is partial; shown separately)."""
import json, numpy as np, pandas as pd, numpy.linalg as la
RAW = '/home/claude/proj/raw'; parts = []
for Y in (2023, 2024, 2025):
    S = pd.read_pickle(f'S{Y}.pkl'); v = pd.read_csv(f'{RAW}/sv_bat_{Y}.csv', encoding='utf-8-sig').set_index('id'); S = S.join(v.squared_up_per_swing.rename('sqs')); S = S[S.sq.notna() & S.sqs.notna()].copy(); P = S[S.pool == 1]; z = lambda c: (S[c] - P[c].mean()) / P[c].std()
    a, b, c = z('zcon'), z('sq'), z('sqs'); sd = lambda x: x[S.pool == 1].std(); cur = (a + b) / 2; S['cur'] = cur; S['c_new'] = (a + c) / 2; S['c_newsd'] = S.c_new * sd(cur) / sd(S.c_new); S['c_sqs'] = c * sd(cur); S['c_zcon'] = a * sd(cur); S['c_sq'] = b * sd(cur); S['zc'] = a; S['zs'] = b; S['zw'] = c
    for n, k in {'H now': 'cur', 'H per-swing': 'c_new', 'H per-swing, same spread': 'c_newsd', 'H per-swing alone': 'c_sqs', 'H Z-contact alone': 'c_zcon', 'H per-contact alone': 'c_sq'}.items(): S[n] = S.Decisions + 2 * S[k] + 3 * S.Power
    fg = pd.DataFrame(json.load(open(f'{RAW}/fg_bat_{Y+1}.json'))); fg = fg[fg.xMLBAMID.notna()].drop_duplicates('xMLBAMID').set_index('xMLBAMID'); fg.index = fg.index.astype(int); sx = pd.read_csv(f'{RAW}/sv_custom_{Y+1}.csv', encoding='utf-8-sig').set_index('player_id')
    for q, w in (('PA', 'PA'), ('wRC+', 'wRC+'), ('OBP', 'OBP'), ('SLG', 'SLG')): S['n_' + q] = pd.to_numeric(fg[w], errors='coerce')
    S['n_xwOBA'] = sx.xwoba; S['Y'] = Y; parts.append(S)
A = pd.concat(parts); A = A[(A.pool == 1) & (A.n_PA >= 300)].dropna(subset=['n_xwOBA', 'n_wRC+']); O = ['n_xwOBA', 'n_wRC+', 'n_OBP', 'n_SLG']; H = [c for c in A if str(c).startswith('H ')]
r = lambda g, x, y: np.mean([np.corrcoef(h[x], h[y])[0, 1] for _, h in g.groupby('Y')]); rng = np.random.default_rng(0)
for lab, N in (('2024-25 seasons', A[A.Y >= 2024]), ('with 2023', A)):
    N = N.reset_index(drop=True); T = pd.DataFrame({h: {o[2:]: r(N, h, o) for o in O} for h in H}).T; idx = [rng.integers(0, len(N), len(N)) for _ in range(1000)]; base = {o: [r(N.iloc[i], 'H now', o) for i in idx] for o in O[:2]}
    for h in H[1:4]:
        for o in O[:2]: T.loc[h, 'beats now: ' + o[2:]] = f"{100*np.mean([r(N.iloc[i], h, o) > b for i, b in zip(idx, base[o])]):.0f}%"
    print(f'\n{lab} (n={len(N)}, by year {N.groupby("Y").size().to_dict()})'); print(T.round(3).fillna('').to_string())
N = A[A.Y >= 2024]; print('\nr among pieces:', N[['zc', 'zs', 'zw', 'Power']].corr().round(2).to_dict('index'))
for o, sc in (('n_xwOBA', 1000), ('n_wRC+', 1)):
    for cols in (['Decisions', 'zc', 'zs', 'Power'], ['Decisions', 'zc', 'zw', 'Power']):
        out = []
        for y in (2024, 2025):          # fit one season pair, test on the other
            t, e = N[N.Y != y], N[N.Y == y]; X = lambda d: np.column_stack([np.ones(len(d)), d[cols]]); b = la.lstsq(X(t), t[o], rcond=None)[0]; out.append(np.corrcoef(X(e) @ b, e[o])[0, 1])
        X = np.column_stack([np.ones(len(N)), N[cols], (N.Y == 2025)]).astype(float); b = la.lstsq(X, N[o], rcond=None)[0]; print(o[2:], 'fitted weights', dict(zip(['Dec', 'Zcon', 'SqUp ' + ('contact' if 'zs' in cols else 'swing'), 'Power'], (b[1:5] * sc).round(1))), 'out-of-pair r', np.round(np.mean(out), 3))
S = pd.read_pickle('S2025.pkl')
