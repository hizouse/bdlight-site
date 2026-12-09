"""Dec 9: adds the prior-defense-support term (support_2027.csv: IP-weighted actual team DRS without framing, runs/9, behind the pitcher
in 2024-26, weights 3/4/5, shrunk: weighted runs / (weighted IP + 300); built by support2027.py in the Project's pitching_era_study). Coefficients refit with it.
Dec 7: re-derive BDL ERA adjustments with the two-stage model that also corrects for Steamer's own team-fielding projection.
Defense terms fit on 2017-26 (DRS projection, Steamer team fielding); Stuff+/Location+/shrink fit on 2021-26 residuals
(Baseball projections Project: pitching_era_study/scripts/exp_sfld3.py). Keeps every other column (teams, Steamer ERA) as is.
Inputs: bdl_pitcher_era_2027.csv, team_defense_2027.csv (DRS projection, def_r9), steamer_fld_2027.csv (Steamer's own 2027 team fielding,
runs per 9, built from FanGraphs player-page Steamer 'Fielding' x Steamer PA; fld_2027.json = per-player values)."""
import os, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__))
B_STUFF, B_LOC, B_SHRINK, B_DRS, B_SFLD, B_SUP = -0.0283, 0.0037, -0.259, -0.960, 0.807, 0.529
E = pd.read_csv(f'{D}/bdl_pitcher_era_2027.csv', dtype={'playerid': str})
SUP = pd.read_csv(f'{D}/support_2027.csv', dtype={'playerid': str}).set_index('playerid').support_r9
E['support_r9'] = E.playerid.map(SUP).round(3)   # no 2024-26 MLB innings -> 0 (as in the backtest)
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
sup = E.support_r9.fillna(0); mu_u = np.average(sup[E.dc_IP > 0], weights=w)
E['adj_support'] = (B_SUP * (sup - mu_u)).round(2)
old = E.BDL_ERA.copy()
E['BDL_ERA'] = (E.steamer_ERA + E.adj_stuff + E.adj_shrink + E.adj_defense + E.adj_support).round(2)
E.to_csv(f'{D}/bdl_pitcher_era_2027.csv', index=False)
TD['era_adj'] = (B_DRS * (TD.def_r9 - mu_d) + B_SFLD * (TD.sFld - mu_f)).round(3)
TD.to_csv(f'{D}/team_defense_2027.csv', index=False)
chg = E.BDL_ERA - old
print(f'pitchers {len(E)}; BDL ERA change: mean {np.average(chg[E.dc_IP > 0], weights=E.dc_IP[E.dc_IP > 0]):+.3f}, mean |change| {chg.abs().mean():.3f}, max |change| {chg.abs().max():.2f}')
print('pool IP-weighted mean ERA: Steamer %.3f, BDL %.3f' % (mu_p, np.average(E.BDL_ERA[E.dc_IP > 0], weights=w)))
print(TD.sort_values('era_adj')[['team', 'def_runs_1450ip', 'steamer_fld_1450ip', 'era_adj']].round(2).to_string(index=False))
big = E.assign(chg=chg)[E.dc_IP >= 100].reindex(columns=['Name', 'Team', 'steamer_ERA', 'BDL_ERA', 'chg', 'adj_defense', 'adj_support'])
print(big.sort_values('chg').head(6).to_string(index=False)); print(big.sort_values('chg').tail(6).to_string(index=False))
