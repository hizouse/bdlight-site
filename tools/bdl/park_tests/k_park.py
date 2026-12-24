"""Project next-season K% walk-forward with no park factor, the current OBP/SLG/HR park inputs, and strikeout-specific factors (Savant 3-yr overall / by side, FanGraphs SO)."""
import sys, re, glob; sys.path.insert(0, 'scripts')
from park_variants import *
NM = dict(zip('Angels Orioles RedSox WhiteSox Guardians Indians Tigers Royals Twins Yankees Athletics Mariners Rays Rangers BlueJays Diamondbacks Braves Cubs Reds Rockies Marlins Astros Dodgers Brewers Nationals Mets Phillies Pirates Cardinals Padres Giants'.split(), 'LAA BAL BOS CHW CLE CLE DET KCR MIN NYY ATH SEA TBR TEX TOR ARI ATL CHC CIN COL MIA HOU LAD MIL WSN NYM PHI PIT STL SDP SFG'.split())); NM.update({'Cleveland': 'CLE', "D-backs": 'ARI', 'Dbacks': 'ARI', 'DevilRays': 'TBR'}); fg = {}
for y in range(2015, 2027):
    d = json.loads(re.search(r'__NEXT_DATA__"[^>]*>(.*?)</script>', open(f'raw/fgpf_{y}.html').read(), re.S).group(1))['props']['pageProps']['dehydratedState']['queries'][0]['state']['data']
    assert len(d) == 30 and d[0]['Season'] == y, y
    for r in d: fg[y, NM[r['Team'].replace(' ', '')]] = r['SO'] / 100
fg = pd.Series(fg); s = PS['so_A'].reindex(fg.index); ok = s.notna(); print('FanGraphs SO deviation per 1.0 of Savant deviation: %.2f (r %.2f); SD Savant %.3f FanGraphs %.3f' % (np.polyfit(s[ok] - 1, fg[ok] - 1, 1)[0], np.corrcoef(s[ok], fg[ok])[0, 1], s.std(), fg.std()))
print('2026 SO factors, half-park (Savant / FanGraphs as published):', {t: (round(half(s[2026, t]), 3), round(fg[2026, t], 3)) for t in ('SEA', 'MIL', 'HOU', 'COL', 'KCR', 'STL')})
# ---- direct check: same hitter across ballparks, PA level
d = []
for y in range(2021, 2026):
    for f in sorted(glob.glob(f'/home/claude/hplus/sc/{y}_*.pkl')): q = pd.read_pickle(f)[['game_pk', 'at_bat_number', 'game_type', 'batter', 'home_team', 'events']]; d.append(q[(q.game_type == 'R') & q.events.notna() & (q.events != '')].assign(Y=y))
d = pd.concat(d).drop_duplicates(['game_pk', 'at_bat_number']); d['so'] = d.events.isin(['strikeout', 'strikeout_double_play']).astype(float); d['tm'] = d.home_team.replace({'AZ': 'ARI', 'CWS': 'CHW', 'KC': 'KCR', 'SD': 'SDP', 'SF': 'SFG', 'TB': 'TBR', 'WSH': 'WSN', 'OAK': 'ATH'})
g = d.groupby(['batter', 'Y', 'tm']).so.agg(['size', 'sum']).reset_index(); g['id'] = g.groupby(['batter', 'Y']).ngroup(); ix = pd.MultiIndex.from_frame(g[['Y', 'tm']])
for nm, v in (('Savant', PS.so_A), ('FanGraphs', fg)):
    x = v.reindex(ix).fillna(1).values - 1; w = g['size'].values; y_ = (g['sum'] / g['size']).values; c = lambda z: z - (np.bincount(g.id, w * z) / np.bincount(g.id, w))[g.id]; X, Yy = c(x), c(y_); u = pd.DataFrame({'b': g.batter, 'a': w * X * Yy, 'c': w * X * X}).groupby('b').sum().values; m = (w * y_).sum() / w.sum(); rng = np.random.default_rng(0); bs = [(lambda t: t[0] / t[1] / m)(u[rng.integers(0, len(u), len(u))].sum(0)) for _ in range(1000)]
    print(f'  {nm}: a hitter\'s K rate moves {u[:,0].sum()/u[:,1].sum()/m:.2f} x the published deviation when batting in that park (90% {np.percentile(bs,5):.2f} to {np.percentile(bs,95):.2f})')
# ---- walk-forward
T = pd.read_pickle(f'{D}/T.pkl'); st, ms, lg = pd.read_pickle(f'{D}/meta.pkl'); T = T[T.Y <= 2026].reset_index(drop=True); b = pd.read_pickle(f'{D}/mlb.pkl'); b['k_t'] = b.SO / b.PA; T = T.merge(b[['mlbam', 'Season', 'k_t']].rename(columns={'Season': 'Y'}), on=['mlbam', 'Y'], how='left'); Lk = lg.k
def fgl(team, year, new=False):
    yr = np.clip(np.asarray(year), 2015, 2026).copy(); tm = np.asarray(pd.Series(team).fillna(''), dtype=object)
    if new: yr[(tm == 'TBR') & (yr == 2025)] = 2024
    o = fg.reindex(pd.MultiIndex.from_arrays([yr, tm])).fillna(1).values
    if new: o = np.where(np.isin(tm, ['ATH', 'TBR']) & (np.asarray(year) == 2024), 1, o)
    return o                                                      # already the effect on a full-season line (see scale line above)
SRC = {'Savant': lambda t, y, n=False: half(look(t, y, T.Bats, 'so', 0, n)), 'Savant by side': lambda t, y, n=False: half(look(t, y, T.Bats, 'so', 1, n)), 'FanGraphs': fgl}
def neut(f):
    Q = T.copy()
    for k in (1, 2, 3): l = (T.Y - k).map(Lk); Q[f'v_k_{k}'] = (T[f'v_k_{k}'] + l) / f(T[f'Team_{k}'], T.Y - k) - l
    return Q
F0 = features(T, st, ms, P, h2=False); pfc = [c for c in F0 if c.startswith('pf_')]; simple = ['c_k', 'l1_k', 'a_pos', 'a_neg', 'a2', 'rel', 'mAAA_k', 'mAA_k', 'mLO_k', 'mAAA_rel', 'mAA_rel', 'mLO_rel']
one = (T.team.notna() & (T.team != '- - -') & T.Team_1.notna() & (T.Team_1 != '- - -')).values; mv = one & (T.team != T.Team_1).values
def fit(F, m=None, cols=None):
    F = F[cols] if cols else F; m = np.ones(len(T)) if m is None else m; p = np.full(len(T), np.nan); w = (1 / (.03 ** 2 + .17 / T.PA_t.clip(lower=1))).values
    for Y in TESTS: tr = ((T.Y >= 2016) & (T.Y < Y) & (T.PA_t >= 1)).values; te = (T.Y == Y).values; p[te] = (Model(**KW).fit(F[tr], (T.k_t / m - T.Y.map(Lk)).values[tr], w[tr]).predict(F[te]) + Lk[Y - 1]) * m[te]
    return p
def suite(cols, tag):
    A = {'No park factor': fit(F0.drop(columns=pfc), cols=cols), 'Current model (OBP/SLG/HR factors)': fit(F0, cols=cols + pfc if cols else None)}
    for n, f in SRC.items():
        mn = f(T.team, T.Y - 1, True); FN = features(neut(f), st, ms, P, h2=False).drop(columns=pfc); A[f'K factor, {n}'] = fit(FN, mn, cols); A[f'  changers only, {n}'] = A['No park factor'] * np.where(mv, mn / f(T.Team_1, T.Y - 1), 1)
    pj = pd.read_pickle(f'{D}/proj.pkl'); S = pj[pj.sys == 'steamer'].set_index(['mlbam', 'Season']).pK; A['Steamer'] = S.reindex(pd.MultiIndex.from_frame(T[['mlbam', 'Y']])).values
    pa = T.PA_t.fillna(0).values; h = np.isin(T.Y, TESTS) & np.isfinite(A['Steamer']); f = SRC['Savant']; dk = f(T.team, T.Y - 1, True) / f(T.Team_1, T.Y - 1) - 1; lev = np.abs(f(T.team, T.Y - 1, True) - 1); base = h & (pa >= 150); mu = {}
    G = {'400+ PA': h & (pa >= 400), '150+ PA': base, 'Team changers 150+': base & mv, 'Changers, K factor moved 2%+': base & mv & (np.abs(dk) >= .02), 'Stayers in extreme K parks (2%+)': base & one & ~mv & (lev >= .02)}; print(f'\n##### {tag}')
    rng = np.random.default_rng(1)
    for lab, m in G.items():
        ii = np.where(m)[0]; w = pa[ii]; B = [rng.integers(0, len(ii), len(ii)) for _ in range(2000)]; print(f'{lab} (n={len(ii)})'); E = {}
        for n, p in A.items():
            e = p - T.k_t.values; bi = {Y: np.average(e[base & (T.Y.values == Y)], weights=pa[base & (T.Y.values == Y)]) for Y in TESTS}; e = (e[ii] - np.array([bi[Y] for Y in T.Y.values[ii]])) * 100; E[n] = e; dd = w * (e ** 2 - E['No park factor'] ** 2)
            print(f'   {n:38s} {np.sqrt(np.average(e**2, weights=w)):.3f}' + ('' if n == 'No park factor' else f'   beats none {100*np.mean([dd[q].sum() < 0 for q in B]):3.0f}%'))
    e = (T.k_t - A['No park factor']).values; q = base & mv; print('changers: miss per unit of half-park K-factor change / league K = %.2f (1 = full effect)' % (np.polyfit(dk[q], e[q], 1, w=np.sqrt(pa[q]))[0] / .225)); return A
suite(None, 'Full BDL inputs'); suite(simple, 'Simple model: past K%, age, and minor-league K% only')
