"""Hitters whose xwOBA ran above/below what their H+ implies: what happened next season?"""
import numpy as np, pandas as pd, numpy.linalg as la
A = pd.read_pickle('A_xw.pkl'); A = A[A.pool == 1].dropna(subset=['xwoba', 'H']).copy()
out = []
for Y, g in A.groupby('Y'):
    b = np.polyfit(g.H, g.xwoba, 1); g = g.assign(pred=np.polyval(b, g.H)); g['res'] = g.xwoba - g.pred
    lg0 = g.xwoba.mean(); n = g[g.pa1 >= 300]; lg1 = n.xw1.mean()
    g['d1'] = (g.xw1 - lg1) - (g.xwoba - lg0)                  # change vs league-level shift (league = this pool's next-year mean)
    g['pred_c'] = g.pred - lg0; g['res_c'] = g.res; g['xw1_c'] = g.xw1 - lg1; out.append(g)
A = pd.concat(out)
def report(lab, D):
    N = D[D.pa1 >= 300].copy(); print(f'\n=== {lab}: {len(D)} hitters with 1,000+ pitches; {len(N)} with 300+ PA next year')
    N['grp'] = pd.qcut(N.groupby('Y').res.rank(pct=True), [0, .1, .25, .75, .9, 1], labels=['bottom 10% (under)', '10-25%', 'middle 50%', '75-90%', 'top 10% (over)'])
    t = N.groupby('grp', observed=True).agg(n=('res', 'size'), H=('H', 'mean'), xwOBA_Y=('xwoba', 'mean'), Hplus_implied=('pred', 'mean'), gap=('res', 'mean'), xwOBA_next=('xw1', 'mean'), change_vs_lg=('d1', 'mean'))
    t['gap kept'] = (t.xwOBA_next - t.xwOBA_Y + t.change_vs_lg * 0 - (N.groupby('grp', observed=True).apply(lambda q: (q.xw1 - q.xw1_c).mean() - (q.xwoba - q.res - q.pred_c).mean(), include_groups=False)) ) * 0
    print(t.drop(columns='gap kept').round(3).to_string())
    X = np.column_stack([np.ones(len(N)), N.pred_c, N.res_c, pd.get_dummies(N.Y, drop_first=True).values.astype(float)]); b = la.lstsq(X, N.xw1_c, rcond=None)[0]
    print(f'next xwOBA (vs league) = {b[1]:.2f} x H+-implied part + {b[2]:.2f} x over/under gap  -> share of the gap that carries over relative to the H+ part: {b[2]/b[1]:.0%}')
    # bootstrap SE of gap coefficient
    rng = np.random.default_rng(0); bs = []
    for _ in range(1000):
        i = rng.integers(0, len(N), len(N)); bs.append(la.lstsq(X[i], N.xw1_c.values[i], rcond=None)[0][2])
    print(f'   gap coefficient 90% interval {np.percentile(bs,5):.2f} to {np.percentile(bs,95):.2f}; also returned to 300+ PA: under {D[D.res < D.groupby("Y").res.transform(lambda v: v.quantile(.1))].pa1.ge(300).mean():.0%}, over {D[D.res > D.groupby("Y").res.transform(lambda v: v.quantile(.9))].pa1.ge(300).mean():.0%}, all {D.pa1.ge(300).mean():.0%}')
    return N
N = report('2024->25 and 2025->26 (full bat tracking)', A[A.Y >= 2024])
report('2023-2025 (incl. 2023)', A)
pd.set_option('display.width', 200)
for asc, lab in ((False, 'Biggest overperformers'), (True, 'Biggest underperformers')):
    s = N.sort_values('res', ascending=asc).head(12)
    print(f'\n{lab} (Y, H+, xwOBA, implied, gap, next xwOBA, next PA)')
    print(s.assign(Y=s.Y)[['name', 'Y', 'H', 'xwoba', 'pred', 'res', 'xw1', 'pa1']].round(3).to_string(index=False))
