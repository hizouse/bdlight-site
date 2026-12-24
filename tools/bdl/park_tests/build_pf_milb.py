"""MiLB one-year park factors by component (same method as the Project's milb_park_factors/scripts/build_pf.py)."""
import numpy as np, pandas as pd, sys
d = pd.read_csv(sys.argv[1])
d['n'] = np.where(d.group == 'hitting', d.PA, d.BF); d['uBB'] = d.BB - d.IBB; d['OB'] = d.H + d.BB + d.HBP; d['OBden'] = d.AB + d.BB + d.HBP + d.SF
COMP = {'R': ('R', 'n'), 'HR': ('HR', 'n'), '2B': ('2B', 'n'), '3B': ('3B', 'n'), 'BB': ('uBB', 'n'), 'SO': ('SO', 'n'), 'AVG': ('H', 'AB'), 'OBP': ('OB', 'OBden'), 'SLG': ('TB', 'AB')}
N0 = 100; COMPLEX = ('Arizona', 'Gulf Coast', 'Florida Complex', 'Dominican', 'Venezuelan'); key = ['season', 'team_id']
meta = d[(d.group == 'hitting') & (d.split == 'h')][key + ['level', 'team', 'league_id', 'league', 'venue_id', 'venue', 'parent_org', 'G']].rename(columns={'G': 'G_home'})
meta['complex'] = meta.league.str.contains('|'.join(COMPLEX)); meta['N'] = meta.groupby(['season', 'league_id']).team_id.transform('size')
FAM = {'Triple-A East': 'International League', 'Triple-A West': 'Pacific Coast League', 'Double-A Central': 'Texas League', 'Double-A Northeast': 'Eastern League', 'Double-A South': 'Southern League',
       'High-A Central': 'Midwest League', 'High-A East': 'South Atlantic League', 'High-A West': 'Northwest League', 'Low-A East': 'Carolina League', 'Low-A Southeast': 'Florida State League', 'Low-A West': 'California League'}
meta['prior_group'] = meta.level + ' ' + meta.league.replace(FAM)
small = meta[~meta.complex].groupby('prior_group').team_id.transform('size') < 40; meta.loc[small[small].index, 'prior_group'] = meta.level + ' (pooled)'
w = d.pivot_table(index=key, columns=['group', 'split'], values=sorted({c for v in COMP.values() for c in v}), aggfunc='sum'); out = meta.set_index(key).copy(); ssn = out.index.get_level_values('season')
for c, (num, den) in COMP.items():
    g = lambda grp, sp, col: w[(col, grp, sp)].reindex(out.index).astype(float)
    xh, nh = g('hitting', 'h', num) + g('pitching', 'h', num), g('hitting', 'h', den) + g('pitching', 'h', den); xa, na = g('hitting', 'a', num) + g('pitching', 'a', num), g('hitting', 'a', den) + g('pitching', 'a', den)
    raw = (xh / nh) / (xa / na); N = out.N.astype(float); park = N * raw / (N - 1 + raw); park = park / park.groupby([ssn, out.league_id]).transform('mean')
    rb = (g('hitting', 'h', num) / g('hitting', 'h', den)) / (g('hitting', 'a', num) / g('hitting', 'a', den)); rp = (g('pitching', 'h', num) / g('pitching', 'h', den)) / (g('pitching', 'a', num) / g('pitching', 'a', den))
    dlog = np.log(rb) - np.log(rp); S = 1 / g('hitting', 'h', den) + 1 / g('hitting', 'a', den) + 1 / g('pitching', 'h', den) + 1 / g('pitching', 'a', den); deriv = (N - 1) / (N - 1 + raw); lp = np.log(park); reg = pd.Series(0.0, index=out.index)
    for lv in out.level.unique():
        m = (out.level == lv) & ~out.complex & np.isfinite(dlog) & np.isfinite(lp) & (xh > 0) & (xa > 0)
        if m.sum() < 30: continue
        dd = dlog[m] - dlog[m].groupby(ssn[m.values]).transform('mean'); dd = dd.clip(dd.quantile(.005), dd.quantile(.995)); k = (dd ** 2).sum() / S[m].sum()
        noise = k * (1 / nh + 1 / na) * deriv ** 2; tl = max(lp[m].var() - noise[m].mean(), 1e-6)
        for pg in out.prior_group[m].unique():
            mg = m & (out.prior_group == pg); th = max(lp[mg].var() - noise[mg].mean(), 0); t2 = max((mg.sum() * th + N0 * tl) / (mg.sum() + N0), 1e-6); wi = t2 / (t2 + noise)
            sel = (out.level == lv) & (out.prior_group == pg) & ~out.complex & np.isfinite(lp); reg[sel] = (wi * lp)[sel]
    pf = np.exp(reg); pf = pf / pf.groupby([ssn, out.league_id]).transform('mean'); pf[out.complex] = 1.0; out[f'pf_{c}'] = pf
out.reset_index().round(4).to_csv('milb_park_factors_1yr.csv', index=False)
