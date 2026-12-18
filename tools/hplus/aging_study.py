"""Component aging (FanGraphs 2015-26), power/strikeout hitters' aging, and whether component x age terms fix BDL's backtest errors."""
import json, numpy as np, pandas as pd, numpy.linalg as la, sys
RAW = '/home/claude/proj/raw'; RF = sys.argv[1]
COMP = {'K%': 'K%', 'BB%': 'BB%', 'ISO': 'ISO', 'Z-Contact%': 'Z-Contact%', 'O-Swing%': 'O-Swing%', 'SwStr%': 'SwStr%', 'EV90': 'EV90',
        'Barrel%': 'Barrel%', 'Bat speed': 'AvgBatSpeed', 'Squared-up%': 'SquaredUpContact%', 'Spd': 'Spd', 'wRC+': 'wRC+', 'OBP': 'OBP', 'SLG': 'SLG'}
rows = []
for y in list(range(2015, 2020)) + list(range(2021, 2027)):
    for r in json.load(open(f'{RAW}/fg_bat_{y}.json')):
        if r.get('xMLBAMID') and r.get('position') != 'P': rows.append({'mlbam': int(r['xMLBAMID']), 'Y': y, 'name': r['PlayerName'], 'age': r.get('Age'), 'PA': r['PA'], **{k: r.get(v) for k, v in COMP.items()}})
B = pd.DataFrame(rows).groupby(['mlbam', 'Y']).agg({'name': 'first', 'age': 'first', 'PA': 'sum', **{k: 'first' for k in COMP}}).reset_index()
for k in COMP: B[k] = pd.to_numeric(B[k], errors='coerce')
B.loc[(B.Y == 2023), ['Bat speed', 'Squared-up%']] = np.nan            # 2023 bat tracking is partial-season
SD = {k: B[B.PA >= 300].groupby('Y')[k].std().mean() for k in COMP}
# ---------- A. aging curves (delta method: same hitter, consecutive seasons, 200+ PA each; weight = harmonic mean of PA)
P = B.merge(B, on='mlbam', suffixes=('', '_n')); P = P[(P.Y_n == P.Y + 1) | ((P.Y == 2019) & (P.Y_n == 2021))]
P = P[(P.PA >= 200) & (P.PA_n >= 200)].copy(); P['w'] = 2 / (1 / P.PA + 1 / P.PA_n); P['ab'] = pd.cut(P.age_n, [0, 25, 27, 29, 31, 33, 35, 50], labels=['≤25', '26-27', '28-29', '30-31', '32-33', '34-35', '36+'])
print('A. Average change in one year, by age in the second season (SD units; for K%, O-Swing%, SwStr% a positive number = worse)')
T = {}
for k in COMP:
    q = P[P[k].notna() & P[k + '_n'].notna()]
    T[k] = q.groupby('ab', observed=True).apply(lambda g: np.average(g[k + '_n'] - g[k], weights=g.w) / SD[k], include_groups=False)
T = pd.DataFrame(T).T; T['pairs'] = [int((P[k].notna() & P[k + '_n'].notna()).sum()) for k in COMP]; T['1 SD ='] = [round(SD[k], 3) for k in COMP]
pd.set_option('display.width', 250); print(T.round(2).to_string())
# ---------- B. power + strikeout hitters
Q = B[B.PA >= 300].copy()
for k in ('ISO', 'K%', 'wRC+'): Q['z' + k] = Q.groupby('Y')[k].transform(lambda v: (v - v.mean()) / v.std())
Q['pk'] = (Q.zISO >= 0.67) & (Q['zK%'] >= 0.67); Q['pw'] = (Q.zISO >= 0.67) & (Q['zK%'] < 0.67)
Q['grp'] = np.where(Q.pk, 'Power + K', np.where(Q.pw, 'Power, normal K', 'Everyone else'))
N = Q.merge(B[['mlbam', 'Y', 'PA', 'wRC+', 'OBP', 'SLG', 'age']].rename(columns=lambda c: c + '_n' if c not in ('mlbam',) else c), on='mlbam')
N = N[((N.Y_n == N.Y + 1) | ((N.Y == 2019) & (N.Y_n == 2021))) & (N.PA_n >= 200)].copy(); N['w'] = 2 / (1 / N.PA + 1 / N.PA_n)
N['ab'] = pd.cut(N.age, [0, 27, 30, 33, 50], labels=['≤27', '28-30', '31-33', '34+'])
print('\nB. Next-season wRC+ change, adjusted for regression to the mean (fit: next wRC+ on this wRC+ within age group); group residual = how much better than expected')
for ab, g in N.groupby('ab', observed=True):
    b = np.polyfit(g['wRC+'], g['wRC+_n'], 1, w=np.sqrt(g.w)); g = g.assign(res=g['wRC+_n'] - np.polyval(b, g['wRC+']))
    s = g.groupby('grp').apply(lambda h: f"{np.average(h.res, weights=h.w):+5.1f} (n {len(h)}, ±{1.96*h.res.std()/np.sqrt(len(h)):.1f})", include_groups=False)
    print(f'  age {ab:6s}', ' | '.join(f'{k}: {v}' for k, v in s.items()))
# ---------- C. BDL walk-forward errors vs age x component
R = pd.read_pickle(RF); R = R[(R.PA_t >= 300) & R.myOBP.notna()].copy(); R['prior'] = R.Y - 1; R.loc[R.Y == 2021, 'prior'] = 2019
Z = B[B.PA >= 100].copy()
for k in COMP: Z['z_' + k] = Z.groupby('Y')[k].transform(lambda v: (v - v.mean()) / v.std())
Z = Z.rename(columns={'Y': 'prior'})[['mlbam', 'prior', 'PA'] + ['z_' + k for k in COMP]]
R = R.merge(Z, on=['mlbam', 'prior'], how='inner'); R['a'] = (R.age - 27).clip(-7, 13)
for t in ('OBP', 'SLG'):
    for sysn in ('my', 'steamer'):
        e = R[t + '_t'] - R[sysn + t]; R[f'e_{sysn}{t}'] = e - e.groupby(R.Y).transform(lambda v: np.average(v, weights=R.loc[v.index, 'PA_t']))
R['pk'] = ((R['z_ISO'] >= 0.67) & (R['z_K%'] >= 0.67)).astype(float)
print(f'\nC. BDL walk-forward errors (actual − projection, 300+ PA targets with a 100+ PA prior season; n = {len(R)})')
print('   Average error by age group, power+K hitters vs others (positive = BDL too low). Steamer shown for comparison.')
R['ab'] = pd.cut(R.age, [0, 27, 30, 33, 50], labels=['≤27', '28-30', '31-33', '34+'])
for t in ('OBP', 'SLG'):
    s = R.groupby(['ab', 'pk'], observed=True).apply(lambda g: pd.Series({'n': len(g), 'BDL': np.average(g['e_my' + t], weights=g.PA_t) * 1000, 'Steamer': np.average(g['e_steamer' + t].fillna(0), weights=g.PA_t) * 1000}), include_groups=False)
    print(f'  {t} (points):'); print(s.round(1).unstack('pk').to_string())
def loyo(cols, t, sub=None):
    D = R if sub is None else R[sub]; D = D.dropna(subset=cols); e0 = e1 = 0; w_ = 0
    for Y in sorted(D.Y.unique()):
        tr, te = D[D.Y != Y], D[D.Y == Y]
        X = lambda d: np.column_stack([d[c] for c in cols]); b = la.lstsq(X(tr) * np.sqrt(tr.PA_t.values)[:, None], tr['e_my' + t] * np.sqrt(tr.PA_t), rcond=None)[0]
        p = X(te) @ b; e0 += np.sum(te.PA_t * te['e_my' + t] ** 2); e1 += np.sum(te.PA_t * (te['e_my' + t] - p) ** 2); w_ += te.PA_t.sum()
    b = la.lstsq(X(D) * np.sqrt(D.PA_t.values)[:, None], D['e_my' + t] * np.sqrt(D.PA_t), rcond=None)[0]
    return np.sqrt(e0 / w_) * 1000, np.sqrt(e1 / w_) * 1000, dict(zip(cols, np.round(b * 1000, 2))), len(D)
print('\n   Leave-one-season-out: does a correction of age x (prior-season component) reduce BDL error? RMSE in points (before -> after); coef = points per SD per year of age over 27')
for k in ('Z-Contact%', 'SwStr%', 'O-Swing%', 'EV90', 'Barrel%', 'K%', 'ISO', 'Bat speed', 'Squared-up%'):
    R['ax'] = R.a * R['z_' + k]
    for t in ('OBP', 'SLG'):
        r0, r1, b, n = loyo(['ax'], t)
        print(f'   {k:12s} {t}: {r0:.1f} -> {r1:.1f}  coef {b["ax"]:+.2f}  (n {n})')
R['apk'] = R.a * R.pk
for t in ('OBP', 'SLG'):
    r0, r1, b, n = loyo(['pk', 'apk'], t); print(f'   power+K flag and age x power+K {t}: {r0:.1f} -> {r1:.1f}  {b}')
R.to_pickle('R_aging.pkl')
