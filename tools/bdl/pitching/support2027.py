"""Final two-stage coefficients with prior defense support (DRS without framing), and 2027 support per pitcher."""
import sys; sys.path.insert(0, '/home/claude/pit')
from evalx import *
import features as FT
X = pd.read_pickle('/home/claude/pit/data/X_support.pkl')
Y = prep(X, years=[2017, 2018, 2019, 2021, 2022, 2023, 2024, 2025, 2026])
D = ['d_sdc_st_DRS', 'd_sdc_st_sFld', 'supK300']   # supK300 from exp_support3.py; S2 = ['x_stuff', 'x_loc', 'pERA_c']
Z = demean(Y, D + S2).values
bD = ridge(Z[:, :3], Y.r.values, Y.IP.values, 50); res = Y.r.values - Z[:, :3] @ bD; t = (Y.Season >= 2021).values
bS = ridge(Z[t][:, 3:], res[t], Y.IP.values[t], 50)
print('coef', dict(zip(D + S2, np.round(np.r_[bD, bS], 4))))
# graded comparison vs published, for the page text
PT = pd.read_pickle('/home/claude/pit/data/pit_team.pkl'); PT['playerid'] = PT.playerid.astype(str); PT = PT[PT.teamid.between(1, 30)]
d = PT.join(FT.T[['DRS_nf']], on=['Season', 'teamid'])
print('2026 team DRS_nf present:', d[d.Season == 2026].DRS_nf.notna().mean())
num = 0; ip = 0
g = d[d.Season.isin([2024, 2025, 2026])].copy(); g['w'] = g.Season.map({2026: 5, 2025: 4, 2024: 3})
g['num'] = g.w * g.IP * g.DRS_nf; g['wip'] = g.w * g.IP
s = g.groupby('playerid')[['num', 'wip']].sum(); s['support_r9'] = s.num / (s.wip + 300)   # shrunk (K = 300 weighted IP; tied K = 0 in the backtest, safer for short histories)
s[['support_r9', 'wip']].to_csv('/home/claude/pit/out/support_2027.csv')
print(s.support_r9.describe())
