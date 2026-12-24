"""Walk-forward test of four MLB park treatments in BDL (final.py settings).
V1 current: raw past stats, overall old/new park factors as ridge inputs.
V2 fixed: target neutralised by the new park's half factor, prediction multiplied back; old-park inputs still fitted.
V3 fixed by batter side: V2 with regressed side-specific factors (new and old).
V4 stat by stat: past 1B/2B/3B/HR/BB/SO neutralised for each season's half park, new park applied as in V2/V3 (V4a overall, V4b by side); no old-park inputs."""
import sys; sys.path.insert(0, 'scripts')
from model import *
import features as FT
KW = dict(gbm=False, alpha=300); P = json.load(open(f'{D}/stage1.json')); PS = pd.read_pickle(f'{D}/pf_side.pkl').drop_duplicates(['pfyear', 'Team']).set_index(['pfyear', 'Team'])
half = lambda x, s=.5: 1 + (x - 1) * s
def look(team, year, bats, comp, side, new=False):
    """full-park factor per row; new=True applies the pipeline's relocation rules"""
    yr = np.clip(np.asarray(year), 2015, 2026).copy(); tm = np.asarray(pd.Series(team).fillna(''), dtype=object)
    if new: yr[(tm == 'TBR') & (yr == 2025)] = 2024
    s = np.where(np.isin(bats, ['L']), 'L', np.where(np.isin(bats, ['S', 'B']), 'S', 'R')) if side else np.full(len(tm), 'A'); out = np.ones(len(tm)); ix = pd.MultiIndex.from_arrays([yr, tm])
    for q in np.unique(s):
        m = s == q; out[m] = PS[f'{comp}_{q}'].reindex(ix[m]).fillna(1).values
    if new: out[np.isin(tm, ['ATH', 'TBR']) & (np.asarray(year) == 2024)] = 1
    return out
def neutral_lines(side):
    b = pd.read_pickle(f'{D}/mlb.pkl'); b = b[b.position != 'P'].reset_index(drop=True); tm = b.Team.replace({'OAK': 'ATH', 'FLA': 'MIA', 'TBD': 'TBR'}); f = {c: half(look(tm, b.Season, b.Bats, c, side)) for c in ('1b', '2b', '3b', 'hr', 'bb', 'so')}
    o = b.copy(); W = {'1B': .89, '2B': 1.26, '3B': 1.60, 'HR': 2.05}
    for c, k in (('1B', '1b'), ('2B', '2b'), ('3B', '3b'), ('HR', 'hr'), ('SO', 'so')): b[c] = b[c] / f[k]
    ub = (o.BB - o.IBB) / f['bb']; b['BB'] = ub + o.IBB; b['H'] = b[['1B', '2B', '3B', 'HR']].sum(axis=1); b['AB'] = o.AB + o.BB - b.BB
    den = b.AB + b.BB + b.HBP + b.SF; b['OBP'] = np.where(den > 0, (b.H + b.BB + b.HBP) / den.clip(lower=1), o.OBP); tb = lambda q: q['1B'] + 2 * q['2B'] + 3 * q['3B'] + 4 * q.HR
    b['SLG'] = np.where(b.AB > 0, tb(b) / b.AB.clip(lower=1), o.SLG); num = lambda q: .69 * (q.BB - q.IBB) + .72 * q.HBP + sum(v * q[k] for k, v in W.items()); b['wOBA'] = o.wOBA + (num(b) - num(o)) / o.PA.clip(lower=1)
    return b
def table(b=None):
    pj = pd.read_pickle(f'{D}/proj.pkl'); pt = pj[pj.sys == 'steamer'][['mlbam', 'Season', 'pteam']].rename(columns={'Season': 'Y'}); orig = FT.load; ps0 = orig()[0]
    if b is not None: FT.load = lambda *_: orig(b)
    try: T, st, ms, lg = FT.build(proj_team=pt)
    finally: FT.load = orig
    if b is not None:                                          # outcomes stay the real, un-neutralised ones
        T = T.drop(columns=['OBP_t', 'SLG_t', 'AB_t']).merge(ps0[['mlbam', 'Season', 'OBP', 'SLG', 'AB']].rename(columns={'Season': 'Y', 'OBP': 'OBP_t', 'SLG': 'SLG_t', 'AB': 'AB_t'}), on=['mlbam', 'Y'], how='left')
    return T, st, ms
def run(T, F, lg, mult=None):
    out = []
    for Y in TESTS:
        tr = ((T.Y >= 2016) & (T.Y < Y) & (T.PA_t >= 1)).values; te = (T.Y == Y).values; r = T.loc[te, ['mlbam', 'Y', 'PlayerName', 'team', 'age', 'PA_t', 'OBP_t', 'SLG_t']].copy()
        for tg in ('OBP', 'SLG'):
            L = lg[tg.lower()]; m = mult[tg] if mult else np.ones(len(T)); y = T[tg + '_t'].values / m - T.Y.map(L).values; w = weights(T, tg).values
            r['my' + tg] = (Model(**KW).fit(F[tr], y[tr], w[tr]).predict(F[te]) + L[Y - 1]) * m[te]
        out.append(r)
    return attach(pd.concat(out))
if __name__ == '__main__':
    _, _, lg = pd.read_pickle(f'{D}/meta.pkl'); T, st, ms = table(); T = T[T.Y <= 2026].reset_index(drop=True); F = features(T, st, ms, P, h2=False); RES = {'V1 current': run(T, F, lg)}
    def mult(side, s=.5): return {tg: half(look(T.team, T.Y - 1, T.Bats, tg.lower(), side, True), s) for tg in ('OBP', 'SLG')}
    new = [c for c in F if c.startswith('pf_') and c.endswith('_new')]; old = [c for c in F if c.startswith('pf_') and c.endswith('_old')]
    RES['V2 fixed, overall'] = run(T, F.drop(columns=new), lg, mult(0))
    Fs = F.drop(columns=new).copy()
    for c in ('obp', 'slg', 'hr'):
        num = 0; tot = 0
        for k in (1, 2, 3): w = T[f'PA_{k}'].fillna(0).values * .75 ** (k - 1); num = num + w * (look(T[f'Team_{k}'], T.Y - k, T.Bats, c, 1) - 1) / 2; tot = tot + w
        Fs[f'pf_{c}_old'] = num / (tot + 300)
    RES['V3 fixed, by side'] = run(T, Fs, lg, mult(1)); N = {}
    for side, lab in ((0, 'V4a stat by stat, overall'), (1, 'V4b stat by stat, by side')):
        Tn, _, _ = table(neutral_lines(side)); Tn = Tn[Tn.Y <= 2026].reset_index(drop=True); assert (Tn.mlbam.values == T.mlbam.values).all() and np.allclose(Tn.SLG_t.fillna(0), T.SLG_t.fillna(0))
        N[side] = features(Tn, st, ms, P, h2=False).drop(columns=new + old); RES[lab] = run(T, N[side], lg, mult(side))
    for s in (.25, .375, .625): RES[f'V4a, new-park share {s}'] = run(T, N[0], lg, mult(0, s))
    pd.to_pickle(RES, f'{D}/park_res.pkl')
    X = T[['mlbam', 'Y', 'Bats', 'Team_1', 'PA_1', 'c_pull'] if 'c_pull' in T else ['mlbam', 'Y', 'Bats', 'Team_1', 'PA_1']].copy()
    for c in ('obp', 'slg'):
        X[f'd_{c}'] = half(look(T.team, T.Y - 1, T.Bats, c, 0, True)) - half(look(T.Team_1, T.Y - 1, T.Bats, c, 0)); X[f'g_{c}'] = half(look(T.team, T.Y - 1, T.Bats, c, 1, True)) - half(look(T.team, T.Y - 1, T.Bats, c, 0, True)); X[f'm_{c}'] = look(T.team, T.Y - 1, T.Bats, c, 0, True)
    X.to_pickle(f'{D}/park_ctx.pkl')
