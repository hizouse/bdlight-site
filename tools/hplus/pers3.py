"""Decision value with batter-specific swing values from the PRIOR three seasons, blended with league average.
For target season Y: personal swing advantage by location (13 regions) = sum of (swing run value - league swing value for that bin & count)
over Y-3..Y-1, divided by max(n, K)  [your rule: his swings fill the first n of K, league average the rest].
Decisions in Y are then scored with his blended swing values:
  pure  : credit = choice value - his own typical value in the bin        = dv_league + (swung - league swing rate) x adj
  skill : credit = choice value - league typical value in the bin         = dv_league + swung x adj"""
import sys, json, numpy as np, pandas as pd, numpy.linalg as la
sys.path.insert(0, '/home/claude/hplus')
Q = {}
def q(y):
    if y not in Q:
        import os
        if not os.path.exists(f'/home/claude/hplus/q{y}.pkl'):
            from pers1 import prep; prep(y).to_pickle(f'/home/claude/hplus/q{y}.pkl')
        Q[y] = pd.read_pickle(f'/home/claude/hplus/q{y}.pkl'); Q[y]['pL'] = Q[y].groupby(['bx', 'bz', 'c']).sw.transform('mean')
    return Q[y]
def prior(Y, nyrs=3):
    s = pd.concat([q(y)[q(y).sw][['batter', 'reg', 'res']] for y in range(Y - nyrs, Y)])
    g = s.groupby(['batter', 'reg']).res.agg(['sum', 'size']); return g
def score(Y, g, K, form):
    if form == 'cap': adj = g['sum'] / np.maximum(g['size'], K)
    else: adj = g['sum'] / (g['size'] + K)
    e = q(Y).join(adj.rename('adj'), on=['batter', 'reg']); a = e.adj.fillna(0)
    dvL = np.where(e.sw, e.vs, e.vt) - e.va
    out = pd.DataFrame({'b': e.batter, 'L': dvL, 'pure': dvL + (e.sw.astype(float) - e.pL) * a, 'skill': dvL + e.sw.astype(float) * a})
    return out.groupby('b')[['L', 'pure', 'skill']].mean() * 100
def fg(y):
    d = pd.DataFrame(json.load(open(f'/home/claude/proj/raw/fg_bat_{y}.json'))['data']).dropna(subset=['xMLBAMID']); d['b'] = d.xMLBAMID.astype(int)
    return d.groupby('b').agg(PA=('PA', 'sum'), wRC=('wRC+', 'first'), wOBA=('wOBA', 'first'), OBP=('OBP', 'first'), SLG=('SLG', 'first'), BB=('BB%', 'first'))
def pc(df, y, x, ctrl):
    X = np.column_stack([np.ones(len(df))] + [df[c] for c in ctrl] + [pd.get_dummies(df.Y, drop_first=True).values.astype(float)])
    ry = df[y] - X @ la.lstsq(X, df[y], rcond=None)[0]; rx = df[x] - X @ la.lstsq(X, df[x], rcond=None)[0]; return np.corrcoef(rx, ry)[0, 1]
if __name__ == '__main__':
    rows = []; G = {Y: prior(Y) for Y in (2024, 2025, 2026)}
    for Y in (2024, 2025, 2026):
        n = G[Y].groupby('batter')['size'].sum(); print(Y, 'prior-3-season swings per hitter (1,000+ pitch hitters): median', int(n.reindex(pd.read_pickle(f'/home/claude/hplus/S{Y}.pkl').query('pitches>=1000').index).median()),
              '| per hitter-region median', int(G[Y]['size'].median()), ', 90th pct', int(G[Y]['size'].quantile(.9)))
    VARS = [('cap', 1000), ('cap', 500), ('cap', 2000), ('bayes', 700)]
    res = []
    for form, K in VARS:
        parts = []
        for Y in (2024, 2025, 2026):
            S = pd.read_pickle(f'/home/claude/hplus/S{Y}.pkl'); S = S[S.pitches >= 1000][['Contact', 'Power']]
            d = score(Y, G[Y], K, form).join(S, how='inner').join(fg(Y).add_suffix('_0'))
            if Y + 1 <= 2026: d = d.join(fg(Y + 1).add_suffix('_1'))
            d['Y'] = Y; parts.append(d)
        D = pd.concat(parts); D = D.dropna(subset=['wRC_0', 'Contact', 'Power'])
        for c in ('L', 'pure', 'skill', 'Contact', 'Power'): D[c + '_z'] = D.groupby('Y')[c].transform(lambda v: (v - v.mean()) / v.std())
        N = D[(D.Y <= 2025) & (D.PA_1 >= 300)].dropna(subset=['wRC_1'])
        for v in ('L', 'pure', 'skill'):
            r = {'version': {'L': 'league only (current)', 'pure': 'blend, pure decisions', 'skill': 'blend, incl. hitting skill'}[v], 'K': f'{form} {K}'}
            for t in ('wRC', 'OBP', 'SLG', 'BB'): r[f'same-season {t}'] = np.mean([np.corrcoef(g[v + '_z'], g[t + '_0'])[0, 1] for _, g in D.groupby('Y')])
            r['same wRC+ beyond C,P'] = pc(D, 'wRC_0', v + '_z', ['Contact_z', 'Power_z'])
            r['next wRC+'] = np.mean([np.corrcoef(g[v + '_z'], g.wRC_1)[0, 1] for _, g in N.groupby('Y')]); r['next wRC+ beyond C,P'] = pc(N, 'wRC_1', v + '_z', ['Contact_z', 'Power_z'])
            r['next OBP beyond C,P'] = pc(N, 'OBP_1', v + '_z', ['Contact_z', 'Power_z'])
            res.append(r)
        print(form, K, 'hitter-seasons', len(D), 'next-season pairs', len(N))
    R = pd.DataFrame(res).drop_duplicates(subset=['version', 'same-season wRC'] ).set_index(['K', 'version'])
    pd.set_option('display.width', 250); print(R.round(3).to_string())
