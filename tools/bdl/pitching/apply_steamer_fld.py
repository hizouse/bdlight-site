"""Dec 7: re-derive BDL ERA adjustments with the two-stage model that also corrects for Steamer's own team-fielding projection.
Defense terms fit on 2017-26 (DRS projection, Steamer team fielding); Stuff+/Location+/shrink fit on 2021-26 residuals
(Baseball projections Project: pitching_era_study/scripts/exp_sfld3.py). Keeps every other column (teams, Steamer ERA) as is.
Inputs: bdl_pitcher_era_2027.csv, team_defense_2027.csv (DRS projection, def_r9), steamer_fld_2027.csv (Steamer's own 2027 team fielding,
runs per 9, built from FanGraphs player-page Steamer 'Fielding' x Steamer PA; fld_2027.json = per-player values)."""
import os, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__))
B_STUFF, B_LOC, B_SHRINK, B_DRS, B_SFLD = -0.0287, 0.0041, -0.252, -0.753, 0.830
E = pd.read_csv(f'{D}/bdl_pitcher_era_2027.csv')
TD = pd.read_csv(f'{D}/team_defense_2027.csv')
SF = pd.read_csv(f'{D}/steamer_fld_2027.csv')
TD = TD.drop(columns=[c for c in ('sFld', 'steamer_fld_1450ip', 'era_adj') if c in TD]).merge(SF, on='team', how='left')
pool = E[E.dc_IP > 0]; w = pool.dc_IP
mu_s = np.average(pool['Stuff+_reg'] - 100, weights=w); mu_l = np.average(pool['Location+_reg'] - 100, weights=w)
mu_p = np.average(pool.steamer_ERA, weights=w)
d = E.Team.map(TD.set_index('team').def_r9); f = E.Team.map(TD.set_index('team').sFld)
has = pool.Team.notna()
mu_d = np.average(pool.Team[has].map(TD.set_index('team').def_r9), weights=w[has]); mu_f = np.average(pool.Team[has].map(TD.set_index('team').sFld), weights=w[has])
E['adj_stuff'] = (B_STUFF * (E['Stuff+_reg'] - 100 - mu_s) + B_LOC * (E['Location+_reg'] - 100 - mu_l)).round(2)
E['adj_shrink'] = (B_SHRINK * (E.steamer_ERA - mu_p)).round(2)
E['adj_defense'] = (B_DRS * (d - mu_d) + B_SFLD * (f - mu_f)).fillna(0).round(2)     # free agents: league average
old = E.BDL_ERA.copy()
E['BDL_ERA'] = (E.steamer_ERA + E.adj_stuff + E.adj_shrink + E.adj_defense).round(2)
E.to_csv(f'{D}/bdl_pitcher_era_2027.csv', index=False)
TD['era_adj'] = (B_DRS * (TD.def_r9 - mu_d) + B_SFLD * (TD.sFld - mu_f)).round(3)
TD.to_csv(f'{D}/team_defense_2027.csv', index=False)
chg = E.BDL_ERA - old
print(f'pitchers {len(E)}; BDL ERA change: mean {np.average(chg[E.dc_IP > 0], weights=E.dc_IP[E.dc_IP > 0]):+.3f}, mean |change| {chg.abs().mean():.3f}, max |change| {chg.abs().max():.2f}')
print('pool IP-weighted mean ERA: Steamer %.3f, BDL %.3f' % (mu_p, np.average(E.BDL_ERA[E.dc_IP > 0], weights=w)))
print(TD.sort_values('era_adj')[['team', 'def_runs_1450ip', 'steamer_fld_1450ip', 'era_adj']].round(2).to_string(index=False))
big = E.assign(chg=chg)[E.dc_IP >= 100].reindex(columns=['Name', 'Team', 'steamer_ERA', 'BDL_ERA', 'chg', 'adj_defense'])
print(big.sort_values('chg').head(6).to_string(index=False)); print(big.sort_values('chg').tail(6).to_string(index=False))
