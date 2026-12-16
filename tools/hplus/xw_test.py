"""H+ (season Y) vs xwOBA (Y+1), compared with xwOBA (Y) and H+ built with DV' in place of decision value. Y = 2023-25."""
import sys, numpy as np, pandas as pd, numpy.linalg as la
sys.path.insert(0, '/home/claude/hplus'); from pers3 import prior, score
RAW = '/home/claude/proj/raw'
def table(Y):
    S = pd.read_pickle(f'S{Y}.pkl').copy()
    S.loc[S.Contact.isna(), 'Contact'] = S.zZcon                     # 2023: no bat-tracking squared-up for a few hitters
    s = score(Y, prior(Y), 1000, 'cap'); S['dvp'] = S.dv + (s.skill - s.L).reindex(S.index).fillna(0)
    P = S[S.pool == 1]; S['zDp'] = (S.dvp - P.dvp.mean()) / P.dvp.std()
    S['H'] = S.Decisions + 2 * S.Contact + 3 * S.Power; S['Hp'] = S.zDp + 2 * S.Contact + 3 * S.Power
    nx = pd.read_csv(f'{RAW}/sv_custom_{Y+1}.csv', encoding='utf-8-sig').set_index('player_id')
    S['xw1'] = nx.xwoba; S['pa1'] = nx.pa; S['Y'] = Y; return S
A = pd.concat([table(Y) for Y in (2023, 2024, 2025)])
def multr(d, xs):
    X = np.column_stack([np.ones(len(d))] + [d[c] for c in xs]); b = la.lstsq(X, d.xw1, rcond=None)[0]; return np.corrcoef(X @ b, d.xw1)[0, 1]
rows = []
for lab, cut in (('1,000+ pitches in Y, 300+ PA in Y+1', 300), ('1,000+ pitches in Y, 100+ PA in Y+1', 100)):
    N = A[(A.pool == 1) & (A.pa1 >= cut)].dropna(subset=['xw1', 'xwoba', 'H', 'Hp'])
    for Y, g in list(N.groupby('Y')) + [('all', N)]:
        r = {'sample': lab, 'Y': Y, 'n': len(g)}
        for c, nm in (('xwoba', 'xwOBA'), ('H', 'H+'), ('Hp', "H+ w/ DV'"), ('Decisions', 'Decisions'), ('zDp', "DV' (z)"), ('Contact', 'Contact'), ('Power', 'Power')):
            r[nm] = np.corrcoef(g[c], g.xw1)[0, 1] if Y != 'all' else np.mean([np.corrcoef(h[c], h.xw1)[0, 1] for _, h in g.groupby('Y')])
        if Y != 'all':
            r['xwOBA+H+'] = multr(g, ['xwoba', 'H']); r["xwOBA+H+ w/DV'"] = multr(g, ['xwoba', 'Hp'])
        else:
            r['xwOBA+H+'] = np.mean([multr(h, ['xwoba', 'H']) for _, h in g.groupby('Y')]); r["xwOBA+H+ w/DV'"] = np.mean([multr(h, ['xwoba', 'Hp']) for _, h in g.groupby('Y')])
        rows.append(r)
R = pd.DataFrame(rows); pd.set_option('display.width', 250); print(R.round(3).to_string(index=False))
# paired bootstrap on pooled 300+ sample: H+ vs xwOBA, Hp vs H
N = A[(A.pool == 1) & (A.pa1 >= 300)].dropna(subset=['xw1', 'xwoba', 'H', 'Hp']).reset_index(); rng = np.random.default_rng(0); w1 = w2 = 0; B = 2000
def r_(g, c): return np.mean([np.corrcoef(h[c], h.xw1)[0, 1] for _, h in g.groupby('Y')])
for _ in range(B):
    g = N.iloc[rng.integers(0, len(N), len(N))]; w1 += r_(g, 'H') > r_(g, 'xwoba'); w2 += r_(g, 'Hp') > r_(g, 'H')
print(f'bootstrap: H+ beats xwOBA in {w1/B:.0%}; H+ w/DV\' beats H+ in {w2/B:.0%}')
print('r(H+, xwOBA same year):', round(np.mean([np.corrcoef(h.H, h.xwoba)[0, 1] for _, h in N.groupby('Y')]), 3), " r(H+, H+ w/DV'):", round(np.mean([np.corrcoef(h.H, h.Hp)[0, 1] for _, h in N.groupby('Y')]), 3))
A.to_pickle('A_xw.pkl')
