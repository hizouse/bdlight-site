"""Stat-by-stat park adjustment with BOTH the old-park removal and the new-park factor at reduced strength."""
import sys; sys.path.insert(0, 'scripts')
import park_variants as pv
from park_variants import *
_, _, lg = pd.read_pickle(f'{D}/meta.pkl'); T, st, ms = table(); T = T[T.Y <= 2026].reset_index(drop=True); R0 = pd.read_pickle(f'{D}/park_res.pkl'); RES = {'V1 current': R0['V1 current'], 'V4a stat by stat, full (0.5)': None}; full = pv.half
for s in (.5, .375, .25, .125):
    pv.half = lambda x, _=.5, s=s: 1 + (x - 1) * s
    Tn, _, _ = table(neutral_lines(0)); Tn = Tn[Tn.Y <= 2026].reset_index(drop=True); F = features(Tn, st, ms, P, h2=False); F = F.drop(columns=[c for c in F if c.startswith('pf_')])
    RES['V4a stat by stat, full (0.5)' if s == .5 else f'V4a both sides at {s}'] = run(T, F, lg, {t: pv.half(look(T.team, T.Y - 1, T.Bats, t.lower(), 0, True)) for t in ('OBP', 'SLG')})
h = pd.read_pickle(f'{D}/R_hybrid.pkl'); RES['Fixed for changers only'] = h; X = pd.read_pickle(f'{D}/park_ctx.pkl'); v1 = RES['V1 current'].reset_index(drop=True); t1 = v1[['mlbam', 'Y']].merge(X, on=['mlbam', 'Y'], how='left').Team_1; mv = (v1.team.notna() & (v1.team != '- - -') & t1.notna() & (t1 != '- - -') & (v1.team != t1)).values
for s in (.375, .25):
    k = f'V4a both sides at {s}'; q = v1.copy(); z = RES[k].reset_index(drop=True)
    for c in ('myOBP', 'mySLG'): q.loc[mv, c] = z.loc[mv, c]
    RES[f'  {s}, changers only'] = q
pd.to_pickle(RES, f'{D}/park_res_soft.pkl')
