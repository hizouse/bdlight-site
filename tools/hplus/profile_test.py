"""Same H+, different shape: do one-tool hitters (one area strong, other two below average) fare differently next season than balanced hitters?"""
import numpy as np, pandas as pd, numpy.linalg as la
RAW = '/home/claude/proj/raw'
A = pd.read_pickle('A_xw.pkl'); A = A[A.pool == 1].dropna(subset=['xwoba', 'H']).copy(); A['batter'] = A.index; A = A.reset_index(drop=True)
for Y in (2024, 2025, 2026):
    c = pd.read_csv(f'{RAW}/sv_custom_{Y}.csv', encoding='utf-8-sig').set_index('player_id')
    m = A.Y == Y - 1; A.loc[m, 'w1'] = A.loc[m, 'batter'].map(c.woba)
F = ['Decisions', 'Contact', 'Power']
def prof(r):
    hi = [f for f in F if r[f] >= 0.5]; lo = [f for f in F if r[f] < 0]
    if len(hi) == 1 and len(lo) == 2: return hi[0] + ' only'
    if all(r[f] >= -0.25 for f in F): return 'Balanced (none below -0.25)'
    return 'Other'
A['prof'] = A.apply(prof, axis=1)
ORDER = ['Balanced (none below -0.25)', 'Power only', 'Contact only', 'Decisions only', 'Other']
def run(lab, D):
    N = D[D.pa1 >= 300].copy(); print(f'\n===== {lab}: {len(D)} hitters (1,000+ pitches); {len(N)} with 300+ PA next season')
    rows = []
    for Y, g in D.groupby('Y'):
        b = np.polyfit(g.H, g.xwoba, 1); D.loc[g.index, 'res0'] = g.xwoba - np.polyval(b, g.H)
    for Y, g in N.groupby('Y'):
        for o in ('xw1', 'w1'):
            b = np.polyfit(g.H, g[o], 1); N.loc[g.index, 'r_' + o] = g[o] - np.polyval(b, g.H)
    N['res0'] = D.res0
    t = pd.DataFrame({
        'n (all)': D.groupby('prof').size(), 'n (next 300+)': N.groupby('prof').size(),
        'H+': N.groupby('prof').H.mean(), 'Dec': N.groupby('prof').Decisions.mean(), 'Con': N.groupby('prof').Contact.mean(), 'Pow': N.groupby('prof').Power.mean(),
        'same-yr xwOBA vs H+': D.groupby('prof').res0.mean(), 'next xwOBA vs H+': N.groupby('prof').r_xw1.mean(), 'next wOBA vs H+': N.groupby('prof').r_w1.mean(),
        'SE next xwOBA': N.groupby('prof').r_xw1.std() / np.sqrt(N.groupby('prof').size()),
        'share 300+ next': D.groupby('prof').pa1.apply(lambda v: (v >= 300).mean())}).reindex(ORDER)
    pd.set_option('display.width', 250); print(t.round(3).to_string())
    # matched by H+ band: power-only vs balanced at the same H+
    N['band'] = pd.cut(N.H, [-99, -2, 0, 2, 4, 99], labels=['<-2', '-2 to 0', '0 to 2', '2 to 4', '4+'])
    p = N[N.prof.isin(ORDER[:3])].pivot_table(index='band', columns='prof', values='xw1', aggfunc=['mean', 'size'], observed=True)
    print('\nNext-season xwOBA by H+ band (mean, n):'); print(p.round(3).to_string())
    # regression with continuous shape: next xwOBA on H+ plus how lopsided (SD across the three areas) and each area beyond H+
    X = np.column_stack([np.ones(len(N)), N.H, N[F].std(axis=1, ddof=0), pd.get_dummies(N.Y, drop_first=True).values.astype(float)]); b = la.lstsq(X, N.xw1, rcond=None)[0]
    print(f'next xwOBA: per H+ point {b[1]*1000:.1f} pts; per 1 SD of lopsidedness (at equal H+) {b[2]*1000:+.1f} pts')
    X = np.column_stack([np.ones(len(N)), N[F].values, pd.get_dummies(N.Y, drop_first=True).values.astype(float)]); b = la.lstsq(X, N.xw1, rcond=None)[0]
    print('free weights (pts per SD):', dict(zip(F, np.round(b[1:4] * 1000, 1))), 'ratio', np.round(b[1:4] / b[1], 2))
run('2024->25, 2025->26', A[A.Y >= 2024].copy())
run('2023-25 (incl. 2023)', A.copy())
N = A[(A.Y >= 2024) & (A.pa1 >= 300)]
for pr in ('Power only', 'Contact only', 'Decisions only'):
    s = N[N.prof == pr].sort_values('H', ascending=False).head(8)
    print(f'\n{pr} examples:', '; '.join(f"{r['name']} {int(r.Y)} H+ {r.H:.1f} xwOBA {r.xwoba:.3f}->{r.xw1:.3f}" for _, r in s.iterrows()))
